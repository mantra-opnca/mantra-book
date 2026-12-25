"""Check Chapters 3–6. Use --arithmetic for the software-independent calculations."""
from pathlib import Path
import math, json, subprocess, sys, tempfile
from statistics import NormalDist

root=Path(__file__).parent.resolve()
model=root.parent/'oral/model.json'
events=root.parent/'oral/events.json'
times=[0,.5,1,2,4,8,12]

def concentration(t,cl):
    k=cl/30
    return 100/30*(math.exp(-k*t)-math.exp(-t))/(1-k)

def close(x,y,limit=1e-5):
    assert abs(x-y)<limit,(x,y)

k=4/30
tmax=math.log(1/k)/(1-k)
area=100/30*((1-math.exp(-12*k))/k-(1-math.exp(-12)))/(1-k)
samples=[concentration(t,4) for t in times]
trap=sum((t-s)*(a+b)/2 for s,t,a,b in zip(times,times[1:],samples,samples[1:]))
expected=dict(continuous=(area,concentration(tmax,4),tmax),sampled=(trap,max(samples),2))
close(100-100*math.exp(-2)-30*samples[3],13.71,.005)
close(4*(50/70)**.75,3.11,.005)
close(.1**2+.03,.04)
close(.3*.1,.03)
close(.09+.04-2*.03,.07)
close(math.sqrt(math.expm1(.09)),.307,.0005)
close((1.071835-samples[5])/.08,-3.13,.005)
for mu,p in [(.03,.809213),(.30,.006210)]:
    close(NormalDist(mu,.08).cdf(.1),p)
print(expected)
if '--arithmetic' in sys.argv:
    sys.exit(0)

def run(*args):
    return subprocess.check_output(["mantra",*args],text=True)
def evaluate(*args):
    return json.loads(run(*args))

with tempfile.TemporaryDirectory() as tmp:
    fast,invalid,wide=[Path(tmp)/f'{name}.json' for name in ('fast','invalid','wide')]
    assert "depot" in run("model","show",model,"--view","map")
    assert "etaCL" in run("model","show",model,"--view","map","--profile","dependency")
    for par,val,out in [('CL','8',fast),('SD','0.16',wide),('CL','-1',invalid)]:
        result=subprocess.run(['mantra','model','set-parameter',model,par,'--value',val,
                               '--require','compiles','--output',out],capture_output=True)
        if out==invalid:
            assert result.returncode and not out.exists() and b'positive domain' in result.stderr
        else:
            result.check_returncode()
    for path,cl in [(model,4),(fast,8)]:
        rows=evaluate('simulate',path,events)
        assert len(rows)==180
        for row in rows:
            close(row['prediction'],concentration(row['time'],cl),1e-10)
    for path,score in [(model,2862.576454),(wide,657.67972)]:
        d=evaluate('evaluate-population',path,events)
        assert d['objective_name']=='LaplaceContinuous' and d['failed_subjects']==0
        assert d['evaluated_subjects']==30
        close(d['objective'],score)
    for kind,values in expected.items():
        reports=evaluate('metrics',model,events,root/(kind+'.json'))['results']
        assert len(reports)==30
        for row in reports:
            a,c,t=row['metrics']
            assert all(m['status']=='ok' for m in row['metrics'])
            for actual,want in zip((a['value'],c['value'],t['time']),values):
                close(actual,want)
    def simulate(n,*opts):
        return evaluate('simulate',model,events,'--seed','178','--replicates','2',
                        '--threads',str(n),*opts)['records']
    data=simulate(1)
    clean=simulate(1,'--no-residual-noise')
    assert data==simulate(2) and len(data)==len(clean)==360
    for x,y in zip(data,clean):
        assert x["eta"]==y["eta"] and x["prediction"]==y["simulated_observation"]
    for i,p,y in [(4,1.211482,1.214935),(184,1.257199,1.135124)]:
        close(data[i]['prediction'],p)
        close(data[i]['simulated_observation'],y)
    print('Profile and simulation checks passed.')
