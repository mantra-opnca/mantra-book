"""Generate the synthetic observations independently of the fitting program."""
import json
import math
import random
from pathlib import Path

def concentration(time, clearance, volume=25, ka=1.4):
    k = clearance / volume
    return 100 / volume * ka / (ka - k) * (math.exp(-k*time) - math.exp(-ka*time))

def trial():
    rng = random.Random(53279)
    records = []
    for i in range(1, 31):
        subject = f"P{i:02}"
        cl = 5 * math.exp(rng.gauss(0, 0.25))
        records.append(dict(subject=subject, time=0, order=0, source_row=len(records),
                            kind="dose", administration="extravascular", amount=100))
        for t in (0.5, 1, 2, 4, 8, 12):
            value = concentration(t, cl) + rng.gauss(0, 0.06)
            records.append(dict(subject=subject, time=t, order=None, source_row=len(records),
                                kind="observation", value=round(value, 6)))
    return dict(schema_version="mantra.events/v1alpha5",
                units=dict(time="h", amount="mg", concentration="mg/L"), records=records)

if __name__ == "__main__":
    Path(__file__).with_name("events.json").write_text(json.dumps(trial(), indent=2)+"\n")
