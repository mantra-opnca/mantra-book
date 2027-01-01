"""Build a MANTRA figure from the five columns of profile.csv."""
import csv
import hashlib
import json
from pathlib import Path

source = Path("profile.csv")
with source.open(newline="") as stream:
    rows = list(csv.DictReader(stream))
rows.sort(key=lambda row: float(row["hour"]))

def column(name):
    values = [float(row[name]) for row in rows]
    return {"name": name, "values": {"kind": "number", "data": values}}

table = {"id": "visits", "columns": [column(k) for k in rows[0]]}

# Draw the interval first so the markers remain visible.
band = {
    "id": "range", "name": "10th to 90th percentile",
    "table": "visits", "role": "distribution",
    "geom": {"kind": "ribbon"}, "opacity": 0.23,
    "mapping": {"x": "hour", "ymin": "p10", "ymax": "p90"},
    "interval": {
        "description": "Central 80% of observed concentrations by visit",
        "source": "Empirical percentiles", "level": 0.8, "scale": "natural",
        "qualification": {"state": "not_stated"}
    }
}
middle = {
    "id": "center", "name": "Visit median",
    "table": "visits", "role": "observed_statistic",
    "geom": {"kind": "line"},
    "mapping": {"x": "hour", "y": "median"}
}
participant = {
    "id": "individual", "name": "P01",
    "table": "visits", "role": "observed",
    "geom": {"kind": "point"},
    "mapping": {"x": "hour", "y": "P01"}
}

figure = {
    "schema_version": "mantra.plot-spec/v1alpha2",
    "title": "P01 and the cohort",
    "analysis": "Oral study",
    "tables": [table],
    "layers": [band, middle, participant],
    "x": {"kind": "continuous", "label": "Time after dose", "unit": "h"},
    "y": {"kind": "continuous", "label": "Concentration", "unit": "mg/L"},
    "provenance": {
        "builder": {"name": "custom.py", "version": "1"},
        "sources": [{"kind": "csv", "id": source.name,
                     "digest": "sha256:" + hashlib.sha256(source.read_bytes()).hexdigest()}]
    }
}
Path("python.spec.json").write_text(json.dumps(figure, indent=2, allow_nan=False) + "\n")
