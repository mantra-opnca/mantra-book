"""Reproduce the paired analyses in a fresh directory, without changing any input."""
import argparse
import json
import math
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
INPUTS = HERE/'inputs'
STUDIES = {
    'frem/longitudinal': 'linear_trajectory',
    'segmented_iov': 'michaelis_menten',
    'model_discrimination': 'nested_ pk_weight',
    'geometric_residuals': 'minimum_distance oral_distance model_geometry',
    'iov_lumped_eta': 'initial_ population.',
    'model_composition': 'pkpd_effect_emax pk_oral_concentration pd_effect_emax',
    'model_events': 'platelet.',
}


def verify_inputs(source):
    for f in INPUTS.iterdir():
        if f.name in ('morris.json', 'sobol.json', 'protocol.json'):
            continue  # Designs transcribed from validation/scripts/qsp_vpop.py
        where = f'fixtures/{f.name}'
        if f.name.startswith('base.'):
            where = 'examples/models/frem-covariates/'+f.name[5:]
        if f.name.startswith('binding.'):
            where = 'fixtures/reactions/'+f.name
        if f.name.startswith('oral_process'):
            where = 'validation/differential_classes/slices/sde/'+f.name
        for study, prefixes in STUDIES.items():
            if f.name.startswith(tuple(prefixes.split())):
                where = f'validation/{study}/fixtures/{f.name}'
        assert f.read_bytes() == (source/where).read_bytes(), where


def run(work):
    def read(name):
        return json.loads((work/(name+'.json')).read_text())

    def write(name, data):
        (work/(name+'.json')).write_text(json.dumps(data, indent=2)+'\n')

    def call(args, out=None, refusal=None):
        command = [os.getenv('MANTRA_BIN', 'mantra'), *shlex.split(args)]
        if out:
            command.extend(['--output', out+'.json'])
        print('mantra', shlex.join(command[1:]), flush=True)
        p = subprocess.run(command, cwd=work, capture_output=True, text=True)
        if refusal:
            assert p.returncode and refusal in p.stderr, p.stderr
            (work/'refusals.txt').open('a').write(p.stderr)
            return
        if p.returncode:
            raise RuntimeError(p.stderr)
        return read(out) if out else json.loads(p.stdout)

    for f in [HERE/'bounds.json', *INPUTS.iterdir(), *(HERE.parent/p for p in (
            'oral/model.json', 'oral/events.json', 'advanced/correlated.json',
            'advanced/sampling.json', 'advanced/prior.json','estimation/pipeline.json'))]:
        shutil.copyfile(f, work/f.name)
    write('X', dict(schema_version='mantra.unit-definitions/v1alpha1', substances=[
        dict(id='X', molar_mass=dict(value=250, unit=dict(symbol='g/mol')))]))
    units = 'units mg{X}/L --to umol{X}/L'
    assert call(units)['factor'] is None
    assert math.isclose(call(units+' --unit-definitions X.json')['conversion']['factor'], 4)
    assert math.isclose(call('units ng/mL --to mg/L')['factor'], .001)
    events = read('events')
    write('one', {**events, 'records': [v for v in events['records'] if v['subject']=='P01']})
    write('release', dict(schema_version='mantra.prior-policy/v1alpha1', label='Release volume',
                          steps=[dict(kind='release', parameters=['V'])]))
    prior = call('prior policy correlated.json --model model.json --request release.json','changed')
    assert prior['policy']['base_digest'] and prior['factors'][0]['family']['dispersion']['sd'] == .2
    results = {}
    oral = ' model.json events.json'
    for key, args in [('ordinary',''), ('bounded',' --trust-region-step conventional --trust-region-bounds bounds.json'),
                      ('occasion',None), ('iov_lumped',None)]:
        fit = call('fit'+(oral+args if args is not None else
                          f' initial_{key}.model.json population.events.json'), key)
        assert fit['converged']
        results[key] = [fit['model']['parameters'][0]['value'], fit['objective']]
        if key == 'ordinary':
            report = fit['uncertainty']
            cl, = [p for p in report['parameters'] if p['parameter']=='CL']
            assert cl['chart']=='log_positive'
            assert report['metric']['parameters'].count('log_CL')==1
        if key == 'bounded':
            assert not fit['uncertainty']['qualification']['qualified']
            assert any(s.startswith('estimate_at_declared_bound: log_CL ')
                       for s in fit['boundary_diagnostics'])
        if key == 'occasion':
            results['occasions'] = fit['diagnostics']['kappa_shrinkage']['kappa_shrinkage'][0]['estimated_count']
    # The bounds resolver matches a chart label exactly. A prefix in a
    # parameter identifier neither selects a chart nor suppresses a transform.
    box = read('bounds')
    box['bounds'][0]['label']='CL'
    write('natural-name',box)
    bounds_args=' events.json --trust-region-step conventional --trust-region-bounds '
    call('fit model.json'+bounds_args+'natural-name.json', refusal='no coordinate CL')
    renamed = read('model')
    model = renamed['scientific_model']
    cl, = [p for p in model['parameters'] if p['id']=='CL']
    assert cl['domain']=='positive'
    cl['id']='log_CL'
    clearance, = [p for p in model['individual_parameters'] if p['id']=='clearance']
    ref, = [p for p in clearance['expression']['args'] if p.get('id')=='CL']
    ref['id']='log_CL'
    write('renamed',renamed)
    call('fit renamed.json'+bounds_args+'bounds.json', refusal='no coordinate log_CL')
    box['bounds'][0]['label']='log_log_CL'
    write('renamed-bounds',box)
    repeat=call('fit renamed.json'+bounds_args+'renamed-bounds.json','renamed-fit')
    assert repeat['converged']
    compare(results['bounded'], [repeat['model']['parameters'][0]['value'],repeat['objective']])
    for name, suffix in [('sites','only'), ('both','iov')]:
        report = call(f'diagnostics one_compartment_iv_bolus_group_{suffix}.model.json '
                      'one_compartment_iv_bolus_group_iov.events.json',name)
        g = report['kappa_group_shrinkage']['kappa_group_shrinkage'][0]
        results[name] = [g['group_count'], g['mean_shrinkage_percent']]
    k = report['kappa_shrinkage']['kappa_shrinkage'][0]
    results['visits'] = [k['estimated_count'], k['mean_individual_shrinkage_percent']]
    small = 'fit oral_distance.model.json one.json'
    call(small, refusal='6 free log-Cholesky')
    fit = call(small+' --allow-fewer-subjects-than-omega-coordinates --max-iterations 1','few')
    assert any('fewer_subjects_than_omega_coordinates' in s for s in fit['boundary_diagnostics'])
    for point in ['zero','mode','given']:
        eta = point if point != 'given' else {v['subject']:[.05] for v in events['records']}
        write(point, dict(schema_version='mantra.evaluation-point/v1alpha1', parameters={},eta=eta))
        doc = call(f'evaluate-point{oral} --chart fit --point {point}.json','at-'+point)
        v = doc['subjects'][0]
        results[point] = [v['eta'][0],v['conditional_nll'],v['eta_score'][0],v['eta_hessian'][0][0],
                          doc['population']['objective']]
    for name, law in [('linear','first-order-gaussian-continuous'),
                      ('three','prior-moment-gaussian-continuous --prior-moment-nodes 3'),
                      ('five','prior-moment-gaussian-continuous --prior-moment-nodes 5')]:
        e = call(f'evaluate-population{oral} --population-objective {law}',name)['evaluation']
        results[name] = e['value']
    request = read('minimum_distance.request')
    section = request.pop('minimum_distance_fit')
    write('distance',request)
    section['estimate'][-1] = 'KA'
    write('train',dict(request,minimum_distance_fit=section))
    geo = 'geometric-residuals model.json one.json '
    record = call(geo+'distance.json','residuals')['records'][0]
    results['foot'] = [record['time'],record['observation'],record['prediction'],
                       record['feet'][0]['time'],record['feet'][0]['response'],record['distance']]
    loss = call(geo+'train.json','loss')['fit']
    assert loss['converged']
    results['loss'] = [loss['start_loss'],loss['loss']]
    law = call('geometric-residuals oral_distance.model.json one.json model_geometry.request.json','law')
    results['density'] = law['records'][0]['law']['negative_log_density']
    design = call('discriminate geometry nested_restricted.model.json nested_full.model.json '
                  'pk_weight.events.json nested_smoke.request.json','geometry')['designs'][0]
    cell = design['cells'][0]
    results['direction'] = cell['tested_direction']
    results['separation'] = cell['separations'][0]
    order = call('inspect-segmentation michaelis_menten.model.json michaelis_menten.events.json '
                 '--ordered-time michaelis_menten.ordered-time.json','order')
    results['cut'] = order['subjects'][0]['counts'][1]
    results['mixture'] = order['mixture_objective']
    for experiment in ('conditional','joint'):
        call('frem simulate base.model.json base.events.json --experiment '+experiment+' --seed 7',experiment)
    data = read('linear_trajectory.events')
    next(r for r in data['records'] if r['source_row']==5)['value'] = 3.6
    write('perturbed',data)
    request = read('linear_trajectory.prediction-request')
    request.pop('cutoff')
    write('retrospective',dict(request,mode='retrospective'))
    for name, rule in [('forecast','linear_trajectory.prediction-request'), ('smooth','retrospective')]:
        for suffix, data in [('', 'linear_trajectory.events'), ('-edited','perturbed')]:
            p = call(f'frem predict linear_trajectory.model.json {data}.json --request {rule}.json',
                     name+suffix)['subjects'][0]
            results[name+suffix] = {v['endpoint']:v['quantiles'] for v in p['predictions'] if v['time']==9}
    assert results['forecast']==results['forecast-edited'] and results['smooth']!=results['smooth-edited']
    call('lower-model model.json','ode')
    sim = 'simulate'+oral+' --seed 12 --replicates 2'
    base = call(sim,'observed')['records']
    grid = call(sim+' --sample-grid 0.25:11.75:0.5','grid')['records']
    assert [v for v in grid if not v.get('grid')] == base
    results['records'] = [len(base),len(grid)-len(base)]
    ode = call(sim.replace('model.json','ode.json'),'ode-sim')['records']
    assert len(base)==len(ode) and all(a['source_row']==b['source_row'] and
        abs(a['prediction']-b['prediction'])<1e-10 for a,b in zip(base,ode))
    fit = call('fit ode.json events.json --ode-solver per_fit --solver-telemetry telemetry.json '
               '--generic-ode-backend integrator --max-iterations 2','solver')
    results['solver'] = fit['ode_solver']
    call('compose pkpd_effect_emax.composition.json --child pk=pk_oral_concentration.model.json '
         '--child pd=pd_effect_emax.model.json','composed')
    mapped = call('compose-rebind-events pkpd_effect_emax.events.json --model composed.json','mapped')
    assert mapped['records'][1]['endpoint']=='pk.CONC'
    export = 'exchange sbml-export ode.json --output oral.xml --certificate conversion.json'
    call(export, refusal='lossy')
    cert = call(export+' --allow-lossy')
    results['losses'] = [v['construct'] for v in cert['entries'] if v['class']=='lossy']
    call('exchange sbml-import oral.xml --observe central_concentration --certificate import.json --allow-lossy','back')
    for level in range(3):
        s = call('simulate oral_process_noise.model.json oral_process_noise.events.json '
                 f'--sde-step 0.125 --seed 17 --sde-refinement {level}',f'noise{level}')
        results[f'noise{level}'] = s['records'][0]['prediction']
    rows = []
    for t in range(0, 1345, 24):
        if t%336==0 or t in (168,504):
            rows.append(dict(time=t, order=0,kind='series_event',series='VISIT'))
        rows.extend([dict(time=t,order=1,kind='observation',value=1.),
                     dict(time=t,order=2,kind='dose',administration='iv')])
    write('visits',dict(schema_version='mantra.events/v1alpha5',units=dict(time='h',amount='mg',concentration='mg/L'),
                        series=[dict(id='VISIT',value=dict(type='marker'),missingness=dict(policy='forbidden'))],
                        records=[dict(row,subject='1',source_row=i) for i,row in enumerate(rows)]))
    for rule in ('prediction','measured'):
        s = call('simulate platelet.model.json visits.json --guard-reads '+rule+' --seed 20',rule)
        results[rule] = [v['prediction'] for v in s['records'][::7]]
    decision=s['records'][21]
    assert decision['time']==504 and round(decision['simulated_observation'],2)==24.34
    assert round(decision['prediction'],2)==25.42
    assert any(e['time']==504 and e['rule']=='hold' and e['register']=='hold' and e['value']==1
               for e in s['model_events'][0]['events'])
    write('metric',dict(schema_version='mantra.derived-metric-request/v1alpha2',target=dict(endpoint='COMPLEX'),
          trajectory=dict(kind='continuous_prediction',window=dict(start=0,end=6),event_side='after'),
          metrics=[dict(id='cmax',kind='maximum')]))
    for name in ['morris','sobol']:
        req = read(name)
        req['evaluands'][0]['supplied']['name']='derived_metric:dosed/cmax'
        write(name+'-peak',req)
        for suffix,target in [('', '--endpoint COMPLEX --time 1.5'),('-peak','--metric cmax --metrics metric.json')]:
            key = name+suffix
            s = call(f'qsp sensitivity binding.model.json protocol.json {key}.json --experiment dosed '
                     f'{target} --points {key}.ndjson',key+'-report')['exploration']['summaries'][0]
            if name=='morris':
                assert all(f['effects_failed']==0 for f in s['factors'])
                results[key] = [f['mu_star'] for f in s['factors']]
            else:
                assert s['rows_total']==s['rows_complete']==1024
                results[key] = [[f['first_order'],f['total']] for f in s['indices']]
    pipe = read('pipeline')
    pipe['stages'][1] = dict(id='sample',optimizer='nuts',config=dict(
        population_objective=dict(kind='bayesian_joint_continuous'),posterior_sampling=read('sampling'),
        population_prior=read('prior')), **{'from':'linear'})
    write('stages',pipe)
    for key, cmd in [('sampler','fit'+oral+' --optimizer nuts --population-objective bayesian-joint-continuous '
                      '--sampling-request sampling.json --population-prior prior.json'),
                     ('pipeline','fit-pipeline'+oral+' stages.json')]:
        cmd += f' --resume {key}-store --checkpoint-every 25'
        first = call(cmd+' --threads 1',key+'-first')
        second = call(cmd+' --threads 2',key+'-second')
        def digest(report):
            if key=='pipeline':
                assert report['ran']==2 and not report['failed']
                report = report['stages'][1]['outcome']['result']
            return report['payload']['result']['draws_artifact']['sha256']
        assert digest(first)==digest(second)
        if key=='sampler':
            store = work/'sampler-store'
            assert len(list(store.iterdir()))==1
            call(cmd.replace('events.json','one.json'),'different')
            assert len(list(store.iterdir()))==2
    write('results',results)
    return results


def compare(a,b,path='results'):
    if isinstance(a,dict):
        assert a.keys()==b.keys(), path
        for k in a:
            compare(a[k],b[k],path+'.'+k)
    elif isinstance(a,list):
        assert len(a)==len(b), path
        for i,v in enumerate(a):
            compare(v,b[i],path+str(i))
    elif isinstance(a,float):
        assert math.isclose(a,b,rel_tol=2e-6,abs_tol=2e-6), (path,a,b)
    else:
        assert a==b,(path,a,b)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',nargs='?',type=Path)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    if args.source:
        verify_inputs(args.source)
    if args.check:
        with tempfile.TemporaryDirectory() as d:
            compare(json.loads((HERE/'results.json').read_text()),run(Path(d)))
    elif args.folder:
        args.folder.mkdir()
        run(args.folder.resolve())
    elif not args.source:
        parser.error('Give a new output folder, --check or --source PATH')
