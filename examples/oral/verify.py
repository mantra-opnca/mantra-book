"""Independent arithmetic checks for readers without the estimation software."""
import json, math
from pathlib import Path
from generate import trial

root=Path(__file__).parent
events=json.loads((root/'events.json').read_text())
assert events == trial()
rows=events['records']
assert len(rows)==210 and len({r['subject'] for r in rows})==30
assert sum(r['kind']=='observation' for r in rows)==180
assert rows[5]['time']==8 and rows[5]['value']==1.071835
v=json.loads((root/'results.json').read_text())['values']
for eta,expected in [(0,0.926619),(v['eta'],1.109636)]:
    clearance=v['CL']*math.exp(eta)
    k=clearance/v['V']
    predicted=100/v['V']*math.exp(-8*k)*v['KA']*(-math.expm1(-8*(v['KA']-k)))/(v['KA']-k)
    assert abs(predicted-expected)<0.00000051
    print(f'{clearance:.3f} L/h   {predicted:.6f} mg/L')
