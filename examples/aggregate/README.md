# Individual observations and reported means

The two-study example uses the synthetic Emax data from the MANTRA aggregate integration study. The reports for S1 supply three arithmetic means. No individual S1 outcomes are required. The [method paper by Ravva, Karlsson and French](https://doi.org/10.1002/sim.6045) motivates the derivation from an individual model and the second-order comparison. The example uses simulated responses and a weight effect on the half-maximal dose. The clinical application in the paper concerns a different endpoint and different studies.

## Reproduction

From this directory run `python3 check.py --arithmetic` with Python 3.11 or later. The check verifies the arm means and the exchange of responses. For the 20 mg arm, the log half-maximal dose is normal. The program integrates the dose fraction and the squared fraction over that single variable on two midpoint grids spanning eight SDs on either side. Multiplication by the corresponding lognormal moments of the independent maximum increment gives the first two raw moments of the increment. Add 25 to the variance for residual error and divide by eight for the variance of the mean.

Run `python3 check.py` with MANTRA on PATH to repeat the five moment calculations, two evaluations and three fits in a temporary directory. The script stops on a failed command or an unconverged fit. The first fit uses six means, the other two use the mixed observations. The only free coordinate is `THETA_WT`. The expected estimates are −1.235, −0.961 and −0.970. The standard errors are on the same scale. No individual data are imputed.

- `model.json` uses the instantaneous concentration after a unit IV bolus as a numerical representation of a continuous response. At time zero, concentration is amount divided by volume. The reciprocal volume encodes the Emax equation. The unit bolus is common to all records, including controls. The treatment dose is the covariate `DOSE` in mg. The response is expressed numerically in mg/L in the package. There is no interpretation of the constructed volume or clearance as a fitted pharmacokinetic parameter.
- `events.json` contains 24 individual observations, three reported means, the sample sizes, the group membership and the design. Weight is in kg. The individual identifiers distinguish participants from arm identifiers.
- `population.json` declares a random population for each aggregate arm, with a normal law for log weight estimated from the reported log-weight mean and SD. The random effects come from the individual model.
- `request.json` specifies the integration rules and conditioning on the estimated weight distributions. `fit.json` adds the held coordinates and the iteration budget. The reported objective value is the negative log likelihood on the undoubled scale.
- `contrast.py` retains the study and arm labels when reducing S0 to three means. Within each arm it uses the arithmetic mean response and the sample mean and variance of natural log weight. The second comparison exchanges the responses of S0A1I1 and S0A1I4 before aggregation.

## Six-study comparison

The base scenario in the MANTRA aggregate integration validation study uses 20, 60, 40, 80, 30 and 50 participants per arm in studies S0 through S5. Every study includes 0, 20 and 160 mg. The analysis of 18 means and the analysis with individual data for S0 use the same simulated trials. The integrated estimates use Gauss-Hermite quadrature. Both fits hold the individual random effect covariance fixed. Only the mixed fit estimates the residual SD. Root mean squared errors use the original scale for the weight exponent and the log scale for the half-maximal dose at 70 kg.

All 24 runs in each analysis returned estimates and intervals, including three runs in each that did not converge. In the analysis of means, the two root mean squared errors were 1.367 and 0.193. In the combined analysis they were 0.557 and 0.172. The nominal 95% intervals covered the generating log baseline in 19 and 20 runs respectively. The prespecified limits were at most 10% failed or unconverged runs and at least 85% coverage.

The six-study results are a separate validation experiment. Run `python3 check.py --arithmetic --source /path/to/mantra` to verify these counts and errors against the validation report. This checks the recorded experiment without repeating the simulations.
