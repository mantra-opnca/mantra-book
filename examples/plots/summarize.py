"""Prepare an example CSV from the simulated oral study in the book."""
import csv
import json
import statistics
import sys
from pathlib import Path

records = json.loads(Path(sys.argv[1]).read_text())["records"]
groups = {}
for r in records:
    if r["kind"] == "dose":
        continue
    assert r["kind"] == "observation"
    visit = groups.setdefault(r["time"], {})
    assert r["subject"] not in visit
    visit[r["subject"]] = r["value"]

with open("profile.csv", "w", newline="") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["hour", "p10", "median", "p90", "P01"])
    for time, visit in sorted(groups.items()):
        assert len(visit) == 30
        q = statistics.quantiles(visit.values(), n=10, method="inclusive")
        out.writerow([time, round(q[0], 8), round(q[4], 8), round(q[8], 8), visit["P01"]])
