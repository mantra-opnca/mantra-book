"""Training data and two correlated size measures for the selection example."""
import json
from pathlib import Path
from runpy import run_path

here = Path(__file__).resolve().parent


def inputs():
    study = run_path(str(here.parent / 'selection/generate.py'))['covariate_study']()
    model = json.loads((here.parent / 'oral/model.json').read_text())
    sm = model['scientific_model']
    clearance = sm['individual_parameters'][0]['expression']
    for key in ['WT', 'SIZE']:
        beta = 'b_' + key
        sm['parameters'].append(dict(id=beta, domain='real', role='structural', value=0., unit=dict(symbol='1')))
        ratio = dict(op='divide', numerator=dict(op='covariate', id=key), denominator=dict(op='constant', value=70.))
        exponent = dict(op='multiply', args=[dict(op='fixed', id=beta), dict(op='log', arg=ratio)])
        clearance['args'].append(dict(op='exp', arg=exponent))
    study['covariates'].append(dict(study['covariates'][0], id='SIZE'))
    rows = []
    for row in study['records']:
        rows.append(dict(row, source_row=len(rows)))
        if row['kind'] == 'covariate_value':
            offset = [-3, 2, 4, -2, -1][(int(row['subject'][1:])-1) % 5]
            rows.append(dict(row, source_row=len(rows), covariate='SIZE', value=row['value']+offset))
    def subset(training):
        return dict(study, records=[r for r in rows if (r['subject'] <= 'P24') == training])
    return model, subset(True), subset(False)


if __name__ == '__main__':
    import sys
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True, parents=True)
    for name, doc in zip(['paired','train','held'], inputs()):
        with (out / (name+'.json')).open('x') as f:
            f.write(json.dumps(doc, indent=2)+'\n')
