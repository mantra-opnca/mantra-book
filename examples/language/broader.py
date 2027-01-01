"""Make the alternative model source beside the pinned volume example."""
import json
from pathlib import Path

source = json.loads(Path('source.json').read_text())
sd = source['calls'][0]['arguments']['sd']
assert sd == {'value': 0.2, 'unit': '1'}
sd['value'] = 0.4
with Path('broader.json').open('x') as out:
    json.dump(source, out, indent=2)
    out.write('\n')
