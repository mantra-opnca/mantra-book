"""Replay Appendix J with the agent submodule of the book's pinned release."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import time

from session import Client, WORK, read

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import release


def run(*cmd, **options):
    return subprocess.run(cmd, text=True, check=True, **options)


def refused(action, reason):
    try:
        action()
    except RuntimeError as exc:
        assert reason in str(exc), exc
    else:
        raise AssertionError("Expected refusal for " + reason)


def replay(agents):
    os.environ.update(AGENTS=str(agents), MANTRA_CLI=shutil.which("mantra"))
    chapter = (ROOT / "chapters/ai-assisted.qmd").read_text()
    specs = (agents / "packages/agents/src/agents/index.ts").read_text()
    specialists = set(re.findall(r'^  name: "(\w+)"', specs, re.M))
    assert len(specialists) == 6 and all(f"`{key}`" in chapter for key in specialists)
    run(sys.executable, HERE / "check.py", "--agents", agents)
    (WORK / "bundles").mkdir(parents=True)
    trial = WORK / "trial"
    run("mantra", "project", "init", trial, "--name", "Oral", stdout=subprocess.DEVNULL)
    for name, budget in [("short", "1"), ("fit", "100")]:
        bundle = WORK / "bundles" / name
        run("mantra", "fit", ROOT / "examples/oral/model.json", ROOT / "examples/oral/events.json",
            "--threads", "1", "--max-iterations", budget, "--bundle", bundle,
            "--output", WORK / (name + ".json"))
        with (WORK / (name + "-attempt.json")).open("w") as out:
            run("mantra", "project", "record-attempt", "--project", trial, "--bundle", bundle, stdout=out)
        assert json.loads(subprocess.check_output(["mantra", "verify-bundle", bundle]))["valid"]

    def session(mode):
        run(sys.executable, HERE / "session.py", mode, timeout=90)

    session("review")
    tools = set(read("read-tools.json"))
    assert len(tools) == 14 and read("capabilities.json")["subject_level_resources"] is False
    assert len(read("runs.json")["rows"]) == 2
    for name, execution, status, iterations in [
            ("short", "partial", "partial", 1), ("fit", "completed", "success", 17)]:
        run_info = read(name + "-summary.json")
        fit = run_info["result"]
        assert run_info["identity"]["attempt_id"] == read(name + "-attempt.json")["attempt_id"]
        assert (run_info["execution_state"], run_info["scientific_status"]) == (execution, status)
        assert fit["converged"] == fit["uncertainty"]["qualification"]["qualified"] == (name == "fit")
        assert fit["population_evaluation"]["status"] == "converged"
        assert fit["iterations"]["count"] == iterations and "parameter_summaries" not in fit["uncertainty"]
        estimates, = (p for p in run_info["artifact_state"]["payloads"] if p["kind"] == "fit_estimates")
        assert estimates["state"] == "present"
    assert read("manifest.json")["attempt_id"] == read("fit-attempt.json")["attempt_id"]
    evaluation = read("model-review.json")["report"]["data"]["evaluation"]
    assert evaluation["records_by_state"]["observed"] == 180
    assert evaluation["first_subject"]["withheld"] == evaluation["first_records"]["withheld"] == "subject_level"
    dv, = evaluation["prediction_ranges"]
    assert dv["endpoint"] == "DV" and dv["records_without_prediction"] == 0
    assert [round(value, 4) for value in dv["range"]] == [0.7765, 2.4254]
    population = read("decomposition.json")["report"]["population"]
    assert population["reconciliation"]["within_tolerance"] and population["failed_subjects"] == 0
    endpoint, = population["endpoints"]
    assert endpoint["records"]["scored"] == 180
    terms = {row["term"]: row["nll"] for row in population["shared"]}
    for actual, expected in [(endpoint["data_nll"], -275.21483), (terms["random_effect_prior"], -5.34628),
                             (terms["laplace_correction"], 83.23166), (population["total_ofv"], -394.65889)]:
        assert math.isclose(actual, expected, abs_tol=1e-5)
    assert math.isclose(population["total_nll"], fit["objective"])

    client = Client(agents / "packages/mcp/src/main.ts", WORK / "mcp-read.json")
    try:
        client.start()
        refused(lambda: client.request("resources/read", uri=estimates["resource"]),
                "allow_subject_level_resources")
        refused(lambda: client.tool("mantra_verify_bundle", bundle_root=0, path="../trial"), "refused")
        page = client.tool("mantra_project_runs", project_id=run_info["identity"]["project_id"], limit=1)
        assert len(page["rows"]) == 1 and page["next_cursor"]
    finally:
        client.close()

    # The stub records the actual context, without sending it to a provider.
    agent = shlex.join(["bun", str(agents / "packages/agents/bin/mantra-agent-diagnostics.ts"),
                        "--provider", "stub", "--project", str(trial.resolve())])
    frame = run("mantra", "ui", "--headless", "162x50", "--dump", "--agent", agent,
                "--script", "palette,type:@Explain the stop,enter,wait-agent:15", WORK / "short.json",
                env={**os.environ, "MANTRA_AGENT_STUB": str(HERE / "stub.json"),
                     "MANTRA_AGENT_RECORD": str(WORK.resolve() / "prompt.jsonl")}, capture_output=True)
    prompt = read("prompt.jsonl")["prompt"]
    assert "pending" in frame.stdout and "through mantra-mcp" in prompt
    assert all(r["attempt_id"] in prompt for r in read("runs.json")["rows"])

    router = shlex.join(["bun", str(agents / "packages/orchestrator/bin/mantra-agent.ts"),
                         "--provider", "stub", "--agents", "navigator,diagnostics"])
    routed = run("mantra", "ui", "--headless", "162x50", "--dump", "--agent", router,
                 "--script", "palette,type:@Show the fit and explain the residuals,enter,wait-agent:15",
                 WORK / "short.json", capture_output=True,
                 env={**os.environ, "MANTRA_AGENT_STUB": str(HERE / "stub.json"),
                      "MANTRA_AGENT_RECORD": str(WORK.resolve() / "routing.jsonl")})
    assert len((WORK / "routing.jsonl").read_text().splitlines()) == 2
    assert all(t in routed.stdout for t in ("[navigator]", "[diagnostics]", "1. details"))
    assert "2. details" not in routed.stdout

    session("stage")
    writable = set(read("write-tools.json"))
    assert tools < writable and len(writable) == 21
    assert all(f"`{tool}`" in chapter for tool in writable)
    step = read("step.json")
    assert step["written"] and not step["submitted"] and step["analysis"]["arguments"] == ["--max-iterations", "100"]
    assert len(json.loads(subprocess.check_output(["mantra", "project", "runs", "--project", trial]))["rows"]) == 2
    session("submit")
    for _ in range(30):
        time.sleep(1)
        session("status")
        if read("status.json")["execution_state"] == "completed":
            break
    result = read("repeat-summary.json")
    assert result["identity"]["attempt_id"] == read("receipt.json")["attempt_id"]
    assert result["result"]["converged"] and math.isclose(result["result"]["objective"], fit["objective"])
    print("Checked both agent contexts, all published tool names, resource refusals, decomposition and repeat fit.")


if __name__ == "__main__":
    release.activate()
    with TemporaryDirectory() as temp:
        os.chdir(temp)
        agents = Path.cwd() / "agents"
        shutil.copytree(Path(os.environ["MANTRA_SOURCE"]) / "agents", agents,
                        ignore=shutil.ignore_patterns(".git", "node_modules"))
        run("bun", "install", "--frozen-lockfile", "--ignore-scripts", cwd=agents)
        replay(agents)
