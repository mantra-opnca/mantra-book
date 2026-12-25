"""Remove six planned samples at one clock time and check the information in Chapter 24."""
import json
from math import sqrt
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

folder = Path(__file__).resolve().parents[1]/'investigations'
sys.path.insert(0,str(folder))
from check import metric, determinant, model, events, run


def errors(g):
    return [sqrt((g[i][i]*g[i-1][i-1]-g[i][i-1]**2)/determinant(g)) for i in (2,0,1)]


def compare(out):
    full = metric([1,4,12],1)
    for t,expected in [(0,[.01198,.01208,.02307]), (1,[.01199,.01208,.02403]),
                       (4,[.01199,.01299,.02436]), (12,[.01336,.01263,.02364])]:
        omitted = metric([t],1)
        g = [[full[i][j]-omitted[i][j]/5 for j in range(3)] for i in range(3)]
        assert abs(determinant(g)/determinant(full)-(0.8 if t else 1))<1e-8
        assert all(abs(x-y)<.000005 for x,y in zip(errors(g),expected,strict=True))
        print(t,*errors(g))
        if '--arithmetic' in sys.argv:
            continue
        doc = json.loads(events.read_text())
        doc['records'] = [row for row in doc['records'] if row['time'] in (0,1,4,12)
                          and not (t and row['time']==t and int(row['subject'][1:])<=6)]
        path = out/f'omit-{t}.json'
        path.write_text(json.dumps(doc,indent=2)+'\n')
        result = run('geometry',model,path,'--request',folder/'path.json')
        (out/f'geometry-{t}.json').write_text(json.dumps(result,indent=2)+'\n')
        info = result['information']
        assert info['kind']=='individual_expected_fim_at_eta_zero'
        for row,ref in zip(info['values'],g,strict=True):
            assert all(abs(x-y)<.001 for x,y in zip(row,ref,strict=True))


if __name__=='__main__':
    if len(sys.argv)==2 and sys.argv[1]!='--arithmetic':
        out = Path(sys.argv[1])
        out.mkdir(parents=True)
        compare(out)
    else:
        with TemporaryDirectory() as tmp:
            compare(Path(tmp))
