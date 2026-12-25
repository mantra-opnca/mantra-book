# Evidence for Chapter 1

The example uses MANTRA 0.1.0 on macOS arm64. [results.json](results.json) records the SHA-256 digest of the executable and the unrounded estimates. A version label alone may describe several builds. The commands below require Python 3 and, for estimation only, a compatible `mantra` on PATH.

## Analyses that can be checked without MANTRA

From the repository root, `python3 examples/oral/verify.py` regenerates the data in memory, checks the file and recomputes the printed predictions. The simulation in [generate.py](generate.py) uses the analytical concentration directly. Seed 53279 determines one normal deviate for log clearance per participant and independent additive errors at the six times. There were 30 doses and 180 measurements. No records were removed or censored. Concentrations were retained to six decimal places.

The 8 h observation for P01 is 1.071835 mg/L. Substitution of the population estimates into the equation in §1.2 gives 0.926619 mg/L. Substitution of the conditional mode for P01 gives 1.109636 mg/L. These calculations check the interpretation of the reported parameters. They do not re-estimate the model.

## Repeating the fit

`python3 examples/oral/check.py` works in an empty temporary directory. It checks the model and events, fits the supplied data with one thread, verifies the bundle and compares all four parameter estimates, the SD of log clearance, the first conditional mode and the objective with the stored values. The absolute tolerance of 0.00001 for this particular regression check is smaller than the displayed precision of the parameter table. It is not a general convergence tolerance. A second run limited to one iteration checks how an incomplete fit is reported.

## Basis for the software descriptions

| Statement in the chapter | MANTRA documentation or validation study | Check on these inputs |
| --- | --- | --- |
| First-order absorption, including equal absorption and elimination rates | Analytical fixtures, first-order extravascular absorption and the equal-rate limit | Compare all six fitted predictions for P01 with the solution evaluated outside the engine. The equal-rate case is covered by the analytical fixtures, not this fit. |
| Conditional normal observations and Gaussian random effects | Likelihood library, built-in normal-family residual models, and likelihood fixtures | Inspect the additive scale, log transform and one-dimensional covariance in the supplied model. The estimated covariance is the square of the SD reported in the chapter. |
| Model package, binding, analysis request and runtime policy | Architecture, data binding and execution contracts | Inspect the supplied versioned model and events. Check the thread count in the run bundle. The strict mode follows the execution contract default. |
| Conditional modes and the named population objective | Population objective fixtures and the method description from `mantra references LaplaceContinuous` | Check the objective name, all 30 conditional statuses and the reported subject counts. |
| Run bundle contents and verification | Portable result artifacts and atomic run bundle validation | Run `mantra verify-bundle run` from the example directory after the chapter commands. This checks file integrity, not model adequacy. |

The studies identify the scope of the implementation checks. The numerical values in Chapter 1 come from this simulation. The literature cited in the chapter provides methodological background and makes no claim about this particular software build.

## Omitting the 8-hour sample

The script marks the 8-hour record for P01 as `missing_observation` and removes the value before a fresh fit. All 30 participants were evaluated. The prediction at the retained time was 1.131514 mg/L. The likelihood fixtures distinguish an observation from a missing record, which contributes zero to the log likelihood. The individual effect is conditional on five measurements from the same person. This is a within-participant interpolation check.
