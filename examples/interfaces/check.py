"""Run the interface examples offline. Optional R and packaged agent checks need local installs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys

from review import reply
from summary import summary

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(path.read_text())


def verify(args, work):
    def cli(*argv, fail=False, **env):
        result = subprocess.run(['mantra',*argv], cwd=work, text=True,
                                capture_output=True, env={**os.environ, **env})
        assert result.returncode == (1 if fail else 0), (argv,result.stderr)
        return result.stdout

    study = [ROOT/'examples/oral/model.json',ROOT/'examples/oral/events.json']
    for name, budget in [('short',1),('fit',100)]:
        bundle = ['--bundle','run'] if budget==100 else []
        cli('fit',*study,'--max-iterations',str(budget),'--threads','1',*bundle,
            '--output',name+'.json',MANTRA_OUTCOME=name+'-outcome.json')
        assert read(work/(name+'-outcome.json'))['status']=='success'
        item = summary(read(work/(name+'.json')))
        assert item['objective_name']=='LaplaceContinuous' and item['failed']==0
        assert item['total']==item['evaluated']==30
        assert item['converged']==item['qualified']==(budget==100)
        assert item['iterations']==(1 if budget==1 else 17)
        assert abs(item['objective']-(2528.168662 if budget==1 else -197.329445))<1e-5
    assert json.loads(cli('verify-bundle','run'))['valid']
    assert (work/'fit.json').read_bytes()==(work/'run/estimates.json').read_bytes()
    screen=cli('ui','--headless','162x50','--dump','--script','palette,type:details,enter','short.json')
    assert all(label in screen for label in ['completed','not converged','LaplaceContinuous','30 evaluated'])
    if args.r:
        for package in ('mantra','mantralite'):
            subprocess.run(['Rscript','--vanilla',HERE/'fit.R',package,work],cwd=ROOT,
                           env={**os.environ,'MANTRA_CLI':shutil.which('mantra')},check=True)
            assert (work/(package+'.json')).read_bytes()==(work/'fit.json').read_bytes()
    catalog=json.loads(cli('commands'))
    assert 'uncertainty' in {cmd['name'] for cmd in catalog['commands']}
    schema='parameter-uncertainty-request'
    view=json.loads(cli('document','show','--schema',schema,'--at','/metric_operator','--format','json'))
    assert 'full_observed_laplace_hessian' in json.dumps(view)
    for name in ['invalid','observed']:
        invalid = name=='invalid'
        check=json.loads(cli('document','check','--schema',schema,'--file',HERE/(name+'.json'),
                             '--format','json',fail=invalid))
        assert check['passed'] != invalid
        layers={layer['layer']:layer for layer in check['layers']}
        assert layers['execution']['state']=='not_run'
        if invalid:
            assert layers['parse_schema']['diagnostics'][0]['instance_pointer']=='/metric_operator'
    cli('uncertainty',*study,'--fit-result','fit.json','--request',HERE/'observed.json',
        '--output','uncertainty.json')
    report=read(work/'uncertainty.json')
    assert report['qualification']['qualified']
    cl,=[p['natural'] for p in report['parameter_summaries'] if p['descriptor']['parameter']=='CL']
    assert abs(cl['estimate']-5.054175)<1e-5 and abs(cl['standard_deviation']-.190138)<1e-5

    # A completed process alone cannot support a convergence claim.
    request=dict(schema_version='mantra.ui-agent-request/v1alpha2',commands=[],
                 reported=[dict(status='completed')])
    assert not reply(request)['proposals'] and 'converged' not in reply(request)['message']
    agents=[(shlex.join([sys.executable,str(HERE/'review.py')]),'The fit did not converge.')]
    if args.agents:
        script=args.agents.resolve()/'packages/agents/bin/mantra-agent-diagnostics.ts'
        agents.append((shlex.join(['bun',str(script),'--provider','stub']),'Inspect the fit record.'))
    for agent, message in agents:
        def frame(action):
            return cli('ui','--headless','162x50','--dump','--agent',agent,'--script',
                       'palette,type:@Explain the stop,enter,wait-agent:15'+action,'short.json',
                       MANTRA_AGENT_STUB=str(HERE/'stub.json'),MANTRA_CLI=shutil.which('mantra'))
        pending=frame('')
        assert all(t in pending for t in [message,'1. details','pending']),pending
        accepted=frame(',palette,type:accept 1,enter,palette,type:report,enter')
        assert 'accepted proposal 1' in accepted and 'details' in accepted
    print('Two fits, bundle, schema refusal, uncertainty and agent review checked.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--r',action='store_true')
    parser.add_argument('--agents',type=Path,help='Path to the optional agent hub with dependencies installed')
    with TemporaryDirectory() as temp:
        verify(parser.parse_args(),Path(temp))
