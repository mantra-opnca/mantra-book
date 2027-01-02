"""Local MCP client for the two oral fits in Appendix J. No model provider."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

WORK = Path("work/assist")


def read(name):
    return json.loads((WORK / name).read_text())


def save(name, data):
    (WORK / name).write_text(json.dumps(data, indent=2) + "\n")


class Client:
    """One outstanding JSON-RPC request at a time over the server's stdio."""

    def __init__(self, server, config):
        self.process = subprocess.Popen(
            ["bun", server, "--config", config.resolve()],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.serial = 0

    def send(self, **message):
        print(json.dumps(dict(jsonrpc="2.0", **message)), file=self.process.stdin, flush=True)

    def request(self, method, **params):
        self.serial += 1
        self.send(id=self.serial, method=method, params=params)
        for line in self.process.stdout:
            reply = json.loads(line)
            if "id" not in reply:  # server notification
                continue
            if reply["id"] != self.serial or "error" in reply:
                raise RuntimeError(reply)
            return reply["result"]
        raise RuntimeError("MCP server stopped. Check stderr and the paths in the configuration.")

    def start(self):
        hello = self.request("initialize", protocolVersion="2025-06-18", capabilities={},
                             clientInfo={"name": "oral-study", "version": "1"})
        if hello["protocolVersion"] != "2025-06-18":
            raise RuntimeError(hello)
        self.send(method="notifications/initialized")
        return [t["name"] for t in self.request("tools/list")["tools"]]

    def tool(self, tool_name, **arguments):
        response = self.request("tools/call", name=tool_name, arguments=arguments)
        if response.get("isError"):
            raise RuntimeError(response.get("structuredContent", response["content"]))
        return response["structuredContent"]

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()


def configure(write):
    config = {
        "mantra": str(Path(shutil.which("mantra")).resolve()),
        "project_roots": [str((WORK / "trial").resolve())],
        "bundle_roots": [str((WORK / "bundles").resolve())],
        "tool_groups": ["read", "write"] if write else ["read"],
        "allow_subject_level_resources": False,
        "work_dir": str((WORK / "scratch").resolve()),
    }
    (WORK / "scratch").mkdir(exist_ok=True)
    name = "mcp-write.json" if write else "mcp-read.json"
    save(name, config)
    return WORK / name


def review(client, project_id):
    runs = client.tool("mantra_project_runs", project_id=project_id)
    save("runs.json", runs)
    for name in ("short", "fit"):
        attempt_id = read(name + "-attempt.json")["attempt_id"]
        bundle = client.tool("mantra_verify_bundle", bundle_root=0, path=name)
        run = client.tool("mantra_run_result", project_id=project_id, attempt_id=attempt_id)
        save(name + "-summary.json", run)
        result = run["result"]
        print(name, attempt_id, "bundle valid", bundle["valid"],
              run["execution_state"], run["scientific_status"],
              "evaluation", result["population_evaluation"]["status"],
              "fit converged", result["converged"],
              "qualified", result["uncertainty"]["qualification"]["qualified"])
    fit = read("fit-summary.json")
    revision = fit["identity"]["revision_id"]
    view = fit["identity"]["view_id"]
    model = client.tool("mantra_model_read", project_id=project_id,
                        revision_id=revision, view_id=view,
                        report="review", evaluate=True)
    save("model-review.json", model)
    attempt_id = fit["identity"]["attempt_id"]
    uri = f"mantra://project/{project_id}/manifest/{attempt_id}"
    manifest = client.request("resources/read", uri=uri)
    save("manifest.json", json.loads(manifest["contents"][0]["text"]))
    if fit["result"]["converged"] is not True:
        raise RuntimeError("Check the full fit before interpreting the objective.")
    report = client.tool("mantra_objective_decomposition", project_id=project_id, run=attempt_id)
    save("decomposition.json", report)
    population = report["report"]["population"]
    print("NLL", population["total_nll"], "OFV", population["total_ofv"])


def stage(client, project_id):
    identity = read("fit-summary.json")["identity"]
    if identity["project_id"] != project_id:
        raise RuntimeError("Review the fits in this project first.")
    step = client.tool("mantra_new_step", project_id=project_id, name="repeat",
                       revision_id=identity["revision_id"], view_id=identity["view_id"],
                       analysis={"command": "fit", "max_iterations": 100})
    save("step.json", step)
    print("written", step["written"], "submitted", step["submitted"], step["analysis"])


def submit(client, project_id):
    step = read("step.json")
    if step["project_id"] != project_id or step["step"] != "repeat":
        raise RuntimeError("Check the step and project.")
    # Keep a second invocation from submitting a duplicate, even after a lost reply.
    with (WORK / "receipt.json").open("x") as output:
        receipt = client.tool("mantra_submit_step", project_id=project_id, step="repeat")
        json.dump(receipt, output, indent=2)
    print("job", receipt["job_id"])


def status(client, project_id):
    receipt = read("receipt.json")
    job = client.tool("mantra_job_status", project_id=project_id, job_id=receipt["job_id"])
    save("status.json", job)
    print(job["job_id"], job["execution_state"])
    if job["execution_state"] == "completed":
        run = client.tool("mantra_run_result", project_id=project_id, attempt_id=receipt["attempt_id"])
        save("repeat-summary.json", run)
        print(run["scientific_status"], run["run_table_result"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = {"review": review, "stage": stage, "submit": submit, "status": status}
    parser.add_argument("action", choices=actions)
    mode = parser.parse_args().action
    write = mode in ("stage", "submit")
    server = Path(os.environ["AGENTS"]).resolve() / "packages/mcp/src/main.ts"
    client = Client(server, configure(write))
    try:
        tools = client.start()
        group = "write" if write else "read"
        save(group + "-tools.json", tools)
        capabilities = client.tool("mantra_capabilities")
        save("capabilities.json", capabilities)
        print("MANTRA", capabilities["mantra_version"], capabilities["tool_groups"], len(tools), "tools")
        projects = client.tool("mantra_project_list")["projects"]
        project, = projects
        if project["project_id"] != read("trial/project.json")["project_id"]:
            raise RuntimeError("Unexpected project.")
        actions[mode](client, project["project_id"])
    finally:
        client.close()


if __name__ == "__main__":
    main()
