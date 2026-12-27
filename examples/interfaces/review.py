"""Read only the fit standing supplied by the TUI. No provider, project reads or jobs."""
import json
import sys


def reply(request):
    response = dict(schema_version="mantra.ui-agent-response/v1alpha1", proposals=[],
                    message="Open just one fit with a recorded convergence assessment.")
    if request.get("schema_version") != "mantra.ui-agent-request/v1alpha2":
        response["message"] = "Unrecognized workspace request."
        return response
    reports = request.get("reported", [])
    if len(reports) != 1:
        return response
    fit = reports[0].get("fit") or {}
    if type(fit.get("converged")) is not bool:
        return response
    status = "converged" if fit["converged"] else "did not converge"
    response["message"] = f'The fit {status}.'
    if any(c["id"] == "details" and c["available"] for c in request["commands"]):
        response["proposals"].append(dict(command="details", argument="",
                                          rationale="Inspect the fit record."))
    return response


if __name__ == "__main__":
    json.dump(reply(json.load(sys.stdin)), sys.stdout)
