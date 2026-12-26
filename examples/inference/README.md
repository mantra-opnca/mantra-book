# Inference and model evaluation

From the book repository run `python3 examples/inference/check.py --arithmetic` for the analytical checks or `python3 examples/inference/check.py` for the complete comparison with MANTRA. The [model and event records](../oral/) are unchanged. All derived event documents, fits and simulations are written to a temporary directory.

## Design and approximation

The structural identifiability documentation defines the noise-free input and output problem. The design identifiability study distinguishes local rank from a second solution with equivalent predictions. In the oral model the second solution can be verified by substitution. The script also checks derivatives by centered differences of size 0.00001 in log coordinates. For the 8-hour schedule, the single nonzero eigenvalue is 30 times the sum of squared sensitivities divided by the observation variance.

The [design request](design.json) uses the conditional expected information for log clearance, log volume and log absorption rate constant at zero random effect, with normal observation error and no marginalization. The two reduced designs retain either participants P01 through P05 or the doses and the 8-hour observations for everyone. No records are reclassified. The separate adequacy calculation follows the adaptive quadrature study. Both fits use the full schedule. The seven-node rule is centered at the conditional mode and scaled by the lower Cholesky factor of the inverse observed conditional Hessian.

## Uncertainty

The geometric uncertainty and covariance failure studies describe the unregularized spectrum and the comparison with the stationary reference. The observed Hessian is calculated for all five fitted coordinates of `LaplaceContinuous`. The draw check uses 200 affine draws in the fitted chart with seed 20260908. The sampling importance resampling study defines the natural-scale weights and fixed reference point. The oral example uses the fitted block covariance and seed 20260908, with 1,000 candidates in each iteration and 200 then 400 resamples. These are checks on the same data, with no repeated-study coverage experiment.

## Predictive checks

The diagnostics study specifies the residual and shrinkage conventions. The visual predictive check and noncompartmental check studies distinguish statistics across observations from statistics across replicates. The [percentile request](vpc.json) and [peak request](nca.json) read the same 200 simulations with seed 87, fixed population estimates and six sample times per participant. The sampled maximum is evaluated at those six times only.

Each row in [the figure data](percentiles.json) gives time in hours, probability, observed percentile and the lower limit, median and upper limit across studies in mg/L. The check independently interpolates the observed percentiles from the concentrations, then compares all 18 rows with MANTRA. The build [redraws the figure](predictive.py) from the recorded data. The results describe simulations of this study design and do not establish predictive accuracy in another population.

The [derived request](profiles.json) reads the same simulations. The window runs from the first sample at 0.5 hours through the last sample at 12 hours. A straight line joins successive values. The MANTRA contracts for the comparisons are described in `docs/vpc.md`, `docs/nca-check.md` and `docs/derived-metrics.md`. The checks use the simulated observations, including residual error. The [extraction script](profile_checks.py) reads the two NCA and two derived plot specifications, checks the tables against the summaries and independently computes the visit percentiles, sampled peaks, tied ranks and durations from the records. For the printed histograms the vertical axis counts studies or participants. The native percentile view uses density.

[Recorded evidence](profile-evidence.json) contains 18 sets of 200 visit percentiles in the order of [percentiles.json](percentiles.json), study medians in replicate order, profile ranks in participant order, histogram bins and counts, derived quantiles and status counts. Values are rounded to nine decimal places after comparison. The ridges use a Gaussian kernel with bandwidth equal to the sample standard deviation times 200 raised to the power −1/5. Each density is scaled to the same maximum height for display. Intervals use the unsmoothed values.

Run these commands from the book root to refresh the evidence after checking the requests and inputs. Omit both `--write` flags to verify the saved files. Follow [CONTRIBUTING.md](../../CONTRIBUTING.md) for the execution record and scientific review.

~~~sh
python3 examples/inference/check.py --write
python3 examples/inference/predictive.py --write
~~~
