"""A three-sample design in the oral study, with a simulation-estimation comparison."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent


def design():
    data = json.loads((here.parent / 'oral/events.json').read_text())
    data['records'] = [r for r in data['records'] if r['time'] in (0, 2, 4, 12)]
    participants = [r['subject'] for r in data['records'] if r['kind'] == 'dose']
    slots = [dict(id='t'+str(i), time=t) for i,t in enumerate([2,4,12],1)]
    point = [dict(target=dict(kind='parameter',id=name), natural_value=value)
             for name, value in [('CL',4), ('V',30), ('KA',1)]]
    request = dict(schema_version='mantra.experimental-design-request/v1alpha2',
                   information=dict(operator=dict(kind='individual_expected_fim_at_eta_zero', step=1e-6),
                                    local_point=dict(coordinates=point)),
                   criterion=dict(kind='d'),
                   singularity=dict(policy='non_evaluable', reciprocal_condition_floor=1e-12),
                   design=dict(horizon=dict(start=0, end=24),
                               groups=[dict(id='all', subjects=participants, samples=slots)]),
                   search=dict(starts=4, seed=2401, max_iterations=80, gradient_tolerance=1e-6,
                               start_spread=1., comparators=dict(grid_points=16, grid_limit=1000, euclidean=False)),
                   simulation_estimation=dict(replicates=20,seed=2402,run_id='three-samples',
                                              start_multiplier=1.3,max_iterations=100,level=.95))
    return data, request


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True,exist_ok=True)
    for file, data in zip(['three.json','design.json'], design()):
        with (folder / file).open('x') as f:
            f.write(json.dumps(data,indent=2)+'\n')
