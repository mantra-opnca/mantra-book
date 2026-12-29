"""Compare the two entry laws, five event checks and two information calculations."""
from pathlib import Path
import json
import math
import shutil
import subprocess
import sys
import tempfile
from prepare import study

here = Path(__file__).resolve().parent

def integrated(entry, time, event, origin):
    # Integrate over z ~ N(0,1) on a uniform grid. No adaptive quadrature.
    def term(z):
        h = .08 * math.exp(math.sqrt(.6)*z)
        def H(t):
            return h*(t+.05*t*t)
        p = math.exp(-z*z/2)
        density = h*(1+.1*time) if event else 1
        return (p*math.exp(-H(time)+(0 if origin else H(entry)))*density,
                p*math.exp(-H(entry) if origin else 0))
    num, den = zip(*(term(i/100) for i in range(-900,901)))
    return -math.log(math.fsum(num)/math.fsum(den))

def arithmetic():
    rows = study('entry')['records']
    for origin, answer in [(True,9.916441),(False,10.420152)]:
        nll = sum(integrated(e['time'],y['time'],y['kind']=='observation',origin)
                  for e,y in zip(rows[1::3],rows[2::3]))
        print('Origin' if origin else 'Entrant', 'reference NLL', nll)
        assert abs(nll-answer)<.00002
    assert round(4*(1-math.exp(-.08*(20+.05*20**2))),4)==3.8370

def exercise(work):
    def read(path):
        return json.loads((work/path).read_text())

    def run(*args, refuse=None):
        r = subprocess.run(['mantra',*args],cwd=work,capture_output=True,text=True,timeout=90)
        if refuse:
            assert r.returncode and refuse in r.stderr, (args,r.stderr)
        else:
            assert not r.returncode,(args,r.stderr)

    for p in here.glob('*.model.json'):
        shutil.copy(p,work)
    subprocess.run([sys.executable,here/'prepare.py'],cwd=work,check=True)
    trial = ['evaluate-population','origin.model.json','entry.events.json','--agq-nodes','15']
    run(*trial,refuse='--entry-law')
    for law in ('entrant','origin'):
        run(*trial,'--entry-law',law+'_population','--output',law+'.json')
        evaluation = read(law+'.json')
        assert evaluation['evaluated_subjects']==4 and not evaluation['failed_subjects']
        assert evaluation['marginal_approximation']['nodes_per_dimension']==15
        if law=='origin':
            parts = evaluation['entry_law']['selection']
            assert [round(parts[key],4) for key in ('scored','survival_to_entry','value')]==[
                12.1553,2.2389,9.9164]
            assert evaluation['entry_law']['objective']=='survival_selected(AdaptiveGaussHermiteContinuous)'
        else:
            assert round(evaluation['objective'],4)==10.4202

    run('document','open','--file','request.json','--draft','interval.json')
    run('document','set','interval.json','/interval','--number','0.8')
    run('document','export','interval.json','--output','narrower.json')
    assert read('narrower.json')==dict(read('request.json'),interval=.8)
    for model, events, estimator in [
        ('origin','entry','kaplan_meier'),('assessed','assessed','turnbull'),
        ('causes','causes','aalen_johansen'),('recurrent_gap','recurrent','mean_cumulative_count'),
        ('recurrent_total','recurrent','mean_cumulative_count')]:
        inputs = [model+'.model.json',events+'.events.json']
        law = ['--entry-law','origin_population'] if model=='origin' else []
        run('simulate',*inputs,*law,'--seed','71','--replicates','20','--output',model+'.sim.json')
        assert not read(model+'.sim.json').get('failures')
        run('vpc',*inputs,'--simulation',model+'.sim.json','--request','request.json',
            '--output',model+'.vpc.json')
        result = read(model+'.vpc.json')
        assert result['replicates']==20 and result['estimator']==estimator
        assert result['unscored_subjects']==0
        curves = result['strata'][0]['curves']
        points = {p['time']:p for p in curves[0]['points']}
        if model=='assessed':
            assert points[6]['observed_bounds']==[.75,1.] and 'median' not in points[6]
            run('plot','vpc','assessed.vpc.json','--output','plot.json')
            run('plot','render','plot.json','--format','svg','--output','event.svg')
            assert '<svg' in (work/'event.svg').read_text()
        if model=='origin':
            assert result['simulated_under']['entry_law']=='origin_population'
            assert points[6]['at_risk']==2 and points[6]['observed']==.5
        if model=='causes':
            assert {c['cause']:c['points'][-1]['observed'] for c in curves}==dict(background=.5,drug=.25)
        if model.startswith('recurrent'):
            assert points[18]['observed']==1.25
            assert points[18]['median']==(2.5 if model.endswith('gap') else 3.375)

    command = ['information','causes.model.json','causes.events.json','--kind']
    run(*command,'event_time_expected_information_at_eta_zero','--output','conditional.json')
    run(*command,'monte_carlo_expected_fim','--samples','2000','--threads','1','--seed','71',
        '--output','scores.json')
    for name,values in [('conditional',[3.837,1.403,1.403]),('scores',[2.090,.621,.938])]:
        info = read(name+'.json')
        assert info['parameters']==['log_H0','log_G']
        a,b = info['values']
        assert [round(v,3) for v in [*a,b[1]]]==values
    print('Entry laws, event curves, plot, document edit and information verified.')

if __name__=='__main__':
    arithmetic()
    if '--offline' not in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            exercise(Path(tmp))
