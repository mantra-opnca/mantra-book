"""Check the source demonstrators, independent calculations and native PBPK reports."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from profile import draw, sample, DATA, SVG

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def inputs(source):
    system = read(HERE/'adult_reduced.system.json')
    compound = read(HERE/'demo_iv.compound.json')
    flows = {o['id']:o['blood_flow']['value'] for o in system['organs'] if 'blood_flow' in o}
    assert sum(flows.values()) == system['cardiac_output']['value'] == 390
    q = flows['gut']+flows['liver']
    intrinsic = compound['hepatic_clearance']['clearance']['value']
    free = compound['fraction_unbound_plasma']/compound['blood_to_plasma_ratio']
    assert round(q*free*intrinsic/(q+free*intrinsic),2) == 12.86
    body = read(HERE/'adult_whole_body.system.json')
    oral = read(HERE/'demo_oral.compound.json')
    liver = oral['hepatic_clearance']
    assert math.isclose(liver['assay']['clearance']['value']*60e-6 *
                        body['microsomal_protein_per_gram_liver']['value'] *
                        body['liver_mass']['value']/liver['fraction_unbound_incubation'],324)
    cat = oral['absorption']['transit']
    k = cat['transit_rate']['value']
    loss = (k/(k+oral['absorption']['rate']['value']))**cat['segments']
    assert round(100*(1-loss),2)==98.01
    assert draw(read(DATA))==SVG.read_text()
    if source:
        for path in HERE.glob('*.json'):
            if path != DATA:
                assert read(path)==read(source/'fixtures/pbpk'/path.name),path
        evidence = read(source/'validation/pbpk/reports/pbpk_evidence.json')
        assert len(evidence['holds'])==36 and all(evidence['holds'].values())
        case = next(c for c in evidence['cases'] if c['case']=='iv bolus')
        assert round(case['curves']['cp']['mantra'][0],5)==read(DATA)['bolus'][61]


def reports(folder):
    get = lambda name: read(folder/'results'/(name+'.json'))
    assert 'pbpk' in get('iv')['extensions'] and get('map')['construct_map']['endpoints']
    audit = get('audit')
    assert audit['flows']['balanced']
    assert len(audit['mass_ledgers'])==2
    for ledger in audit['mass_ledgers']:
        assert ledger['rows'] and all(abs(r['residual'])<1e-4 for r in ledger['rows'])
    bolus = next(r for r in audit['mass_ledgers'] if r['subject']=='bolus:typical')
    assert round(bolus['rows'][1]['body'],3)==79.168
    trial = get('trial')
    assert not trial.get('failures') and all(r['status']=='ok' for r in trial['metrics'])
    for arm,expected in [('bolus',[6.6334,27.027,0,13.911]),('infusion',[6.6277,1.461,1,13.899])]:
        values = {m['metric']:m['value'] for m in trial['metrics'] if m['arm']==arm}
        for key,value in zip(('auc_0_24','cmax','tmax','urine_24'),expected):
            assert abs(values[key]-value)<0.0005
    fit = get('fit')
    assert fit['fit']['converged'] and fit['header']['objective_name']=='DeterministicMechanisticLikelihood'
    assert {r['parameter']:round(r['value'],3) for r in fit['estimates'] if not r.get('held')} == {
        'demo_iv_CLINT':64.623,'demo_iv_KP_rest':1.281}
    summary = get('checks')['summary']
    assert summary==dict(verification_held=5,verification_failed=0,validation_held=2,validation_failed=0,not_run=0)
    cohort = get('cohort')
    ledger = (folder/'results/ledger.ndjson').read_text().splitlines()
    header, *candidates = map(json.loads,ledger)
    assert header['schema_version']=='mantra.qsp-cohort-ledger/v1alpha1'
    assert sorted(row['candidate'] for row in candidates)==list(range(40))
    assert len(candidates)==cohort['requested']==40 and cohort['accepted']==38
    assert cohort['rejected']==dict(implausible=1,impossible_bounds=1) and not sum(cohort['failed'].values())
    ratio, = get('oral')['ratio_summaries']
    assert ratio['requested']==ratio['evaluated']==38
    assert [round(ratio[k],4) for k in ('geometric_mean','p05','p95')]==[.5552,.3987,.7904]
    assert {r['ratio']:round(r['value'],3) for r in get('ddi')['ratios'] if r['status']=='ok'}=={
        'auc_ratio':6.430,'cmax_ratio':1.979,'auc_m1_ratio':.426}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--offline',action='store_true')
    args=parser.parse_args()
    inputs(args.source)
    if not args.offline:
        assert sample()==read(DATA)
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for file in HERE.glob('*.json'):
                shutil.copy(file,folder)
            subprocess.run(['sh',HERE/'run.sh'],cwd=folder,check=True)
            reports(folder)
    print('PBPK examples checked.')
