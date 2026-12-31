"""Reproduce Chapters 17–21 with independent arithmetic and optional MANTRA runs."""
import hashlib
import json
import math
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from groups import inputs

here = Path(__file__).resolve().parent
model, events = [here.parent / 'oral' / name for name in ('model.json', 'events.json')]
size_model, training, held = inputs()
train_ids, held_ids = [{r['subject'] for r in d['records']} for d in (training, held)]
assert len(train_ids) == 24 and len(held_ids) == 6 and not train_ids & held_ids
values = [[r['value'] for r in training['records'] if r.get('covariate') == k] for k in ['WT','SIZE']]
assert round(statistics.correlation(*values), 3) == .982
s = math.log(1.2)
assert round(4*math.exp(-s*s), 2) == 3.87
assert round(1-statistics.NormalDist().cdf(math.log(5/4)/s), 2) == .11
assert round(4*math.exp(.0392), 2) == 4.16
if '--arithmetic' in sys.argv:
    sys.exit(0)


def close(a, b, tol=.00005):
    assert abs(a-b) < tol, (a, b)


def run(command, *args, source=model, data=events, output='result.json'):
    path = folder/output
    subprocess.run(['mantra', *command.split(), source, data, *args, '--output', path], check=True)
    return json.loads(path.read_text())


def stage(method, objective, *args, **kwargs):
    return run('fit', '--optimizer', method, '--population-objective', objective, *args,
               **kwargs)['payload']['result']


def median8(report):
    observations = report['simulation']['records']
    assert len(observations) == 3600
    return statistics.median(r['simulated_observation'] for r in observations if r['time'] == 8)


def evaluate(source):
    p = stage('importance-sampling', 'importance-sampling-continuous', '--importance-request',
              here/'is.json', source=source)
    assert p['total_subjects'] == 30 and p['qualified'] and p['failed_draws'] == p['zero_weight_draws'] == 0
    return p


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    prior = here/'prior.json'
    close(median8(run('prior predictive','--request',prior,'--replicates','20')), 1.281508)
    informed = run('fit','--population-prior',prior)
    assert informed['converged'] and informed['population_prior']['objective'] == 'map(LaplaceContinuous)'
    close(informed['model']['parameters'][0]['value'], 4.989428)
    close(informed['population_prior']['components']['likelihood'], -197.047679)
    close(informed['objective'], -194.847377)
    sample = stage('nuts','bayesian-joint-continuous','--sampling-request',here/'sampling.json',
                   '--population-prior',prior,output='chains.json')
    assert not sample['qualification']['qualified']
    counts = sample['counts']
    assert counts['warmup_divergences'] == 26 and counts['warmup_failed_transitions'] == 5
    assert counts['divergences'] == counts['failed_transitions'] == 0
    close(sample['coordinates'][0]['r_hat'], 1.179506)
    close(sample['coordinates'][0]['ess_bulk'], 9.564394)
    close(median8(run('simulate','--posterior-sample',folder/'chains.json','--posterior-thin','10')), 1.023799)
    gibbs=stage('metropolis-gibbs','bayesian-joint-continuous','--sampling-request',here/'sampling.json',
                '--population-prior',prior,output='centered.json')
    assert all(c['sampling']['omega_exact_draws']==100 for c in gibbs['chains'])
    recorded=json.loads((here.parent/'investigations'/'clearance.json').read_text())
    for report,means,passes,rhat in [(sample,[4.71348,4.84599],236400,1.01),
                                       (gibbs,[5.00269,5.02020],66000,1.12)]:
        assert not report['qualification']['qualified'] and report['total_subjects']==30
        assert report['counts']['sampling_subject_passes']==passes, report["counts"]
        close(report['coordinates'][2]['r_hat'],rhat,.005)
        for chain,expected in enumerate(means):
            values=[math.exp(d['population'][0]) for d in report['draws'] if d['chain']==chain]
            assert len(values)==100
            close(statistics.mean(values),expected)
            for x,y in zip(values,recorded[report['optimizer']][chain],strict=True):
                close(math.log(x),y,1e-7)
    close(gibbs['coordinates'][0]['ess_bulk'],205.26115)
    close(gibbs['coordinates'][0]['ess_tail'],156.67824)
    print('Reproduced both unqualified samples and predictive simulations')

    em = stage('saem','stochastic-approximation-em','--threads','4')
    assert em['stop'] == 'stationary' and len(em['iterations']) == 300
    assert not any(row['failed'] for row in em['chains']['proposals'])
    close(em['stationarity']['newton_decrement'], .001273)
    close(em['objective'], -197.329078)
    weighted=stage('importance-em','importance-sampling-em','--threads','4')
    assert weighted['total_subjects']==30 and weighted['stop']=='stationary'
    assert weighted['draws_evaluated']==98940 and weighted['final_evaluation']['qualified']
    steps=weighted['iterations']
    assert [r['mode_placed_subjects'] for r in steps]==[30,0,1,0,0,30,0]
    assert all(r['zero_weight_draws']==r['failed_draws']==0 for r in steps)
    close(steps[0]['population_moves'][0]['to'],4.702317)
    last,=steps[-1]['ascents']
    assert last['accepted'] and last['draws_per_subject']==899
    for key,z in [('lower_bound',-.67449),('upper_bound',1.64485)]:
        close(last[key],last['delta_q']+z*last['standard_error'],1e-9)
    close(weighted['objective'],-197.339836)
    close(weighted['objective_standard_error'],.04189985)
    result = evaluate(model)
    close(result['objective'], 2862.573136)
    close(result['standard_error'], .041862)
    close(result['subjects'][0]['negative_log_likelihood'], 107.925292)
    close(result['subjects'][0]['standard_error'], .007681)
    close(result['subjects'][0]['effective_sample_size'], 965.71546)

    grid = stage('npag','discrete-mixing-continuous','--support-request',here/'grid.json',output='grid.json')
    assert len(grid['support']) == 11 and grid['evaluated_points'] == 744 and not grid['failed_points']
    close(sum(p['weight'] for p in grid['support']), 1, 1e-8)
    assert grid['certificate']['duality_gap'] < 3e-10 and grid['probes']['failed'] == 0
    close(grid['probes']['largest_directional_derivative'], 1.51222e-6, 1e-9)
    path = folder/'grid.json'
    req = dict(schema_version='mantra.imm-request/v1alpha1', update_grid='each_observation',
               support_digest='sha256:'+hashlib.sha256(path.read_bytes()).hexdigest(),
               transition=dict(kind='stay_or_jump', p_jump=0))
    request = folder/'imm.json'
    request.write_text(json.dumps(req))
    report = run('imm','--imm-request',request,'--support-distribution',path)
    assert not report['failed_subjects'] and len(report['subjects']) == 30
    updates = report['subjects'][0]['updates']
    close(grid['support'][1]['weight'], .251008)
    close(updates[0]['probabilities'][1], .28512)
    close(updates[-1]['probabilities'][1], .968377)
    for person, direct in zip(report['subjects'], grid['subjects'], strict=True):
        assert person['subject'] == direct['subject']
        for x,y in zip(person['updates'][-1]['probabilities'], direct['weights'], strict=True):
            close(x,y,1e-7)
    print('Verified sequential and direct probabilities on the frozen support')

    for key, train, final, score in [('vi',161.02646,153.21957,-148.61594),
                                     ('encoder',-128.56698,-128.69107,-144.00209)]:
        fit = stage('variational','gaussian-variational-bound','--variational-request',
                    here/(key+'.json'),'--threads','1')
        assert fit['stop']=='budget' and not any(r['failed_trials'] for r in fit['iterations'])
        close(fit['objective'],final)
        close(fit['training_objective'],train)
        if key=='encoder':
            close(fit['amortization_gap']['total'],15.444008)
            gaps=dict(fit['amortization_gap']['subjects'])
            assert len(gaps)==30
            for who,value in [('P11',6.53686),('P19',2.25145),('P20',2.24356)]:
                close(gaps[who],value)
            close(fit['iterations'][-1]['observation'],-183.100256)
            close(fit['iterations'][-1]['divergence'],54.533279)
            for k,total in [(1,15.337474),(2,15.443990),(20,15.444008)]:
                rules=json.loads((here/'encoder.json').read_text())
                rules['amortization']['gap_steps']=k
                alt=folder/'diagnostic.json'
                alt.write_text(json.dumps(rules))
                repeat=stage('variational','gaussian-variational-bound','--variational-request',
                             alt,'--threads','1')
                assert repeat['model']==fit['model']
                close(repeat['amortization_gap']['total'],total,1e-6)
        package = json.loads(model.read_text())
        package['scientific_model'] = fit['model']
        fitted = folder/(key+'.model.json')
        fitted.write_text(json.dumps(package))
        close(evaluate(fitted)['objective'],score)
    for name, doc in [('paired',size_model),('train',training)]:
        (folder/name).write_text(json.dumps(doc))
    fit = run('fit','--optimizer','group-lasso','--group-lasso-request',here/'penalty.json',
              source=folder/'paired',data=folder/'train')
    assert fit['converged'] and fit['group_lasso']['groups'][1]['zeroed']
    close(fit['group_lasso']['components']['likelihood'],-165.11446)
    close(fit['group_lasso']['components']['penalty'],.390638)
    print('Compared both variational stages and verified grouped selection')
