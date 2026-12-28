"""Run both exposure rules on the same data, fit and innovations."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
MANTRA = os.environ.get("MANTRA_BIN", "mantra")


def study():
    with TemporaryDirectory() as folder:
        fit, output = Path(folder)/'fit.json', Path(folder)/'risks.json'
        subprocess.run([MANTRA,'fit','model.json','events.json','--threads','2','--output',fit],
                       cwd=HERE,check=True)
        assert json.loads(fit.read_text())['converged']
        subprocess.run([MANTRA,'causal-er','model.json','events.json','dynamic.json',
                        '--fit',fit,'--output',output],cwd=HERE,check=True)
        grid, = json.loads(output.read_text())['grids']
        risks = {c['regime']:c['cumulative_risk'][-1] for c in grid['curve']}
        assert abs(risks['reduce']-0.487164)<1e-6 and abs(risks['hold']-0.457630)<1e-6
        contrast, = grid['contrasts']
        assert abs(contrast['risk_difference']-(risks['hold']-risks['reduce']))<1e-10
        assert abs(contrast['mc_standard_error']-.0013212)<1e-6
        assert {row['regime']:row['interval_verdicts']['extrapolation_dominated']
                for row in grid['positivity']} == {'hold':10,'reduce':2}
        print('Dynamic regimes, contrast, simulation error and support reproduced.')


if __name__=='__main__':
    study()
