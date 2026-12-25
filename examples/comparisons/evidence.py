"""Check the applications against independent arithmetic and a local MANTRA validation tree."""
import argparse
import json
from math import log, sqrt
from pathlib import Path

here = Path(__file__).resolve().parent
studies = {
    'qsp_vpop': [('equilibrium_only','-3.19','-1.53'),('with_early_response','-3.19','-2.11'),
                 ('0.75','0.1570','0.1346','0.0270','0.1278','0.2958')],
    'decision_uncertainty': [('70.0','2','2'),('75.0','9','9'),('80.0','9','9')],
    'causal_er': [('MANTRA g-formula','16.15','47.76','63.91','0/250'),
                  ('ground truth (sampled trials)','16.43','48.00','64.43'),
                  ('Dose-mediated confounding','+1.53','-14.35'),
                  ('PK-mediated confounding','+2.85','-19.85'),
                  ('extended','250','200','sparse pk','refit','0.93 / 0.94','20.6','250/250'),
                  ('extended','250','200','sparse pk','fixed imputation','0.94 / 0.94','20.6','250/250')],
    'mie_bioequivalence': [('shared: AUC0-inf','2.3e-11','5.08e-02'),
                            ('paired GMR 0.837245','0.838089'),
                            ('200 NumPy subjects','0.85699','0.85602')],
    'model_composition': []
}
for stage,variance,rate in [('simultaneous','26.9','2.2'),('PPP&D','26.9','2.2'),
                            ('PPP','37.7','3.7'),('IPP','27.1','2.2'),('IPPSE','27.0','2.2')]:
    name = 'effect-compartment Emax | '+stage+' | '
    studies['model_composition'].append((name+'100 | 0 | 100 / 100',))
    for label,value in [('pd.EC50','6.5'),('omega[pd.ETA_EC50]',variance),('pd.KE0',rate)]:
        studies['model_composition'].append((name+chr(96)+label+chr(96),'| '+value+'% |'))


def source_check(source):
    for study,checks in studies.items():
        lines = (source/'validation'/study/'README.md').read_text().splitlines()
        for row in checks:
            if not any(all(v in line for v in row) for line in lines if line.startswith('|')):
                raise SystemExit(f'Check {study} against changed source evidence: {row}')


assert round(37.7/26.9,2)==1.40 and round(sqrt(.25/120),3)==.046
assert round(.8**(1/3),3)==.928
for dose,extra,total in [(70,.008257,.009726),(75,.000479,.001948),(80,.001820,.003289)]:
    loss = log(dose/76.6589)**2
    assert round(loss,6)==extra and round(loss+.001469,6)==total
assert [round(sqrt(x*75),2) for x in [70,80]]==[72.46,77.46]
assert round(63.91-47.76-14.35-1.53,2)==.27 and round(-19.85-2.85,2)==-22.7
assert round(sqrt(.94*.06/250),3)==.015 and round(sqrt(2*.1**2/50),3)==.02
rows = json.loads((here.parent/'inference/percentiles.json').read_text())
assert len(rows)==18 and all(low<=obs<=high for t,q,obs,low,mid,high in rows)
assert [12,.1,.145447,.137321,.209541,.282557] in rows
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source',type=Path)
args = parser.parse_args()
if args.source:
    source_check(args.source)
