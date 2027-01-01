# Clearance limits across occasions

Run from the book root with MANTRA on PATH. The [MANTRA validation study](https://github.com/mantra-opnca/mantra/tree/main/validation/random_effect_transforms/kappa) supplies the three model packages, events and original results under the [license](../../../reference/model-library/LICENSE.txt) and [notice](../../../reference/model-library/NOTICE.txt). The comparisons across repeated studies, the lognormal control and the tail calculations are book exercises.

```sh
python3 examples/shape/occasion/study.py --repeat --workers 3
python3 examples/shape/occasion/figures.py --write
```

The first command runs 123 fits. Omit `--repeat` to rerun only the three fits in the validation example. Use `--offline` to recalculate the summaries from [estimates.json](estimates.json) alone. Add `--source ../mantra` to compare the inputs and fitted results against the source checkout. Updating the record requires that comparison, `--repeat` and `--record`. Each worker runs a separate study with four threads per fit. Each arm has the same observations and fitting budget as the comparator. The verifier checks every requested fit and stops on a missing result or a changed convergence outcome.

## Simulation

The generators reproduce every record from `validation/scripts/generate_kappa_transforms_truth_recovery.py` (seed 20260921) and `validation/scripts/generate_random_effect_transforms_truth_recovery.py` (skewness and tail weight together, seed 20260918). The oral generator takes the observation times and dose records from [the subject study](../skew.events.json). Both generators floor simulated values at 0.000001 mg/L and round to eight decimal places. The fits treat those values as observations. This feature of the validation simulations limits interpretation of absolute fit quality.

The 20 additional seeds are the consecutive integers 20260922 through 20260941. The three designs use the same seed list. Within each occasion study, volume varies between participants and clearance varies independently across four doses. The control uses the same underlying normal deviates for volume, clearance and observation error, replacing the generating clearance distribution with a lognormal having the same median and log interquartile range. The oral study has one clearance per participant and uses the original oral study starts. A repeat excludes the original data set. These comparisons describe the specified designs and give no general operating characteristics.

## Calculations

The fitted quantile is the fitted clearance parameter times the exponential of the transformed Gaussian quantile. For the generating sinh–arcsinh law, invert the transformation at a fitted limit $x$ to calculate the probability below it.

$$
F(x)=\Phi\left(\frac{\sinh\{\delta\operatorname{asinh}(\log(x/CL))-\epsilon\}}{\omega}\right).
$$

Here $\omega$ denotes the SD of the underlying Gaussian deviation at the relevant level. The upper tail has probability $1-F(x)$. These probabilities integrate over the known population. They do not count fitted individual deviations. The signed error in a quantile is $100(\widehat Q/Q-1)$. The summary averages the absolute errors over the paired converged fits, with counts relative to all attempted pairs. The record retains both arms of every incomplete pair, including the boundary diagnostics for the oral study. For the occasion fits, `plateau` records the warning about a step smaller than the objective can resolve.

The tail calibration and repeated-study plots are calculations from the fits. MANTRA reports the raw occasion-effect diagnostics under `diagnostics.kappa_shrinkage.kappa_shape`. Run `python3 examples/shape/occasion/figures.py` without `--write` to check the published drawings.
