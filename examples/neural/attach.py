"""Attach the initialized Learn network to both rates in the hybrid exercise."""
from pathlib import Path
import json
import sys


def correction(package):
    model = package["scientific_model"]
    rates = model["components"][0]["derivatives"]
    assert rates[0]["right"] == rates[1] and rates[1]["network"] == "Exchange"
    states = rates[1]["inputs"]
    assert [s["id"] for s in states] == ["Central", "Peripheral"]
    forward = dict(op="network", network="Learn", output="Rate", inputs=states)
    reverse = dict(forward, inputs=states[::-1])
    change = dict(op="subtract", left=forward, right=reverse)
    flux = dict(op="add", args=[rates[1], change])
    rates[0]["right"] = rates[1] = flux
    return package


if __name__ == "__main__":
    src, dst = map(Path, sys.argv[1:])
    dst.write_text(json.dumps(correction(json.loads(src.read_text())), indent=2) + "\n")
