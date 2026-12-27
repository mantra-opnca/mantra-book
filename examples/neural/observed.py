"""Join one complete synthetic replicate to the design by original record number."""
from pathlib import Path
import json
import math
import sys


def observations(design, report):
    if report['provenance']['replicates'] != 1 or report.get('failures'):
        raise ValueError("Expected one complete replicate")
    by_row = {r['source_row']: r for r in design['records'] if r['kind'] == 'observation'}
    for generated in report['records']:
        row = by_row.pop(generated['source_row'])
        value = generated['simulated_observation']
        if (generated['record_state'] != 'observed' or value is None or
                not math.isfinite(value) or
                any(row[k] != generated[k] for k in ('subject', 'time'))):
            raise ValueError("Invalid measurement or unmatched design")
        row['value'] = value
    if by_row:
        raise ValueError("Incomplete simulation")
    return design


if __name__ == '__main__':
    design, report, output = map(Path, sys.argv[1:])
    data = observations(json.loads(design.read_text()), json.loads(report.read_text()))
    output.write_text(json.dumps(data, indent=2) + '\n')
