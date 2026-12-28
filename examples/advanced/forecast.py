"""Train on P01-P24, verify the encoder and forecast the remaining six participants."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ORAL = HERE.parent/'oral'


def study(folder):
    def save(name, data):
        path = folder/name
        path.write_text(json.dumps(data, indent=2)+'\n')
        return path

    def run(name, model, events, request):
        output = folder/(name+'.json')
        subprocess.run([os.environ.get('MANTRA_BIN','mantra'), 'fit', model, events,
                        '--threads','1','--no-uncertainty','--optimizer','variational',
                        '--population-objective','gaussian-variational-bound',
                        '--variational-request',save(name+'.request.json',request),
                        '--output',output], check=True)
        return json.loads(output.read_text())['payload']['result']

    data = json.loads((ORAL/'events.json').read_text())
    for name,train in [('training',True),('held',False)]:
        rows = [r for r in data['records'] if (r['subject'] <= 'P24') == train]
        save(name+'.json',dict(data,records=rows))
    model = json.loads((ORAL/'model.json').read_text())
    request = json.loads((HERE/'encoder.json').read_text())
    request['amortization']['observation_input'] = 'population_whitened'
    train = run('train',ORAL/'model.json',folder/'training.json',request)
    model['scientific_model'] = train['model']
    request['iterations'] = 0
    request['amortization'].update(start=train['amortized_encoder'],read_only=True,
        pretraining_iterations=0,warmup_iterations=0,gap_steps=0,
        verification=dict(refinement_steps=10,importance_draws=400,proposal_scale=1.5,
                          minimum_effective_sample_size=100,maximum_weight_share=0.2,
                          maximum_posterior_sd_ratio=1.5),
        forecast=dict(prediction_time=4,draws=400,level=0.90))
    result = run('read',save('fitted.json',model),folder/'held.json',request)
    report = result['frozen_read']
    assert train['stop']=='budget' and 'objective' not in result
    assert not report.get('failures')
    check = report['verification']['importance']
    assert [s['subject'] for s in check['subjects'] if not s['qualified']]==['P25','P29','P30']
    assert abs(check['subjects'][0]['effective_sample_size']-23.38)<0.01
    forecast = report['forecast']
    assert forecast['held_out_observed_records']==forecast['scored_records']==12
    assert forecast['observation_coverage']==4/12 and forecast['latent_coverage']==2/12
    print('Six encoder reads, three flagged. Four of twelve held observations in the observation bands.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir()
        study(args.output)
    else:
        with TemporaryDirectory() as folder:
            study(Path(folder))
