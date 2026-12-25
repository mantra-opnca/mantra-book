# Worked comparisons across the book

From the root of the book, run `python3 examples/investigations/check.py` with MANTRA on PATH. The program uses a temporary directory. The three-visit design comparison runs five searches. With `--arithmetic` the same script uses Python alone to reconstruct sensitivities, distances and the objectives at the five selected schedules. It does not repeat the searches. Run `python3 examples/investigations/figures.py` to compare the deposited figures with the records. Use `--write` only after reviewing a change to the numbers.

## Fits and paths

* Chapters 8 and 10 use the same oral model, 30 participants, a single thread and 100 iterations available for each optimizer. The trace for a descent method records the point before the update. Compare final objectives at the reported model, including unconverged estimates. The variance calculation changes one parameter at a time in the Fisher scoring solution. Run `python3 examples/investigations/check.py --slice` to print those evaluations.
* Chapter 11 uses [the path request](path.json) with expected information conditional on zero individual deviation in the three log structural parameters. The check compares both endpoints with direct evaluation of the oral solution, orders the branches by absorption rate and confirms failure for the design with only one distinct time. The accompanying curvature validation uses analytic geometries with known signs and a separate predictive comparison in a nonlinear pharmacodynamic model.
* Chapter 24 uses [the scenario generator](planning.py). All three populations have the same conditional residual SD. Recompute a matrix for each rate before averaging, taking a determinant or forming relative efficiencies. The script computes the mean of the lower quarter by sorting the outcomes and taking only the needed share of the last weight. The five searches are separate from the 40 simulation-estimation fits in [the application examples](../applications/).

## Conditional distributions

The [estimation example](../estimation/check.py) checks the first two-stage update against the conditional modes and curvatures. The [predictive checks](../inference/check.py) use the same 200 simulated studies with two binning and correction requests. The [inference calculations](../advanced/check.py) compare two joint samplers, reconstruct all 400 retained log clearances in [the trace](clearance.json), test the final importance EM bounds and vary the budget for individual searches following encoder training. Neither posterior sample is qualified.

## Independent validation examples

Run `python3 examples/investigations/evidence.py` for the arithmetic or add `--source ~/mantra` to check the published numerical results against a MANTRA validation tree. The installed pre-push hook runs both. Source checks compare saved validation results. They do not repeat the large simulation campaigns.

| Chapter | Study and scientific check |
| --- | --- |
| 7 | Endpoint decomposition uses the same parent records at two conditional modes and reconciles the shared terms. |
| 10 | The saddle reset study checks directional curvature by second differences and tests both signs of the exchange symmetry. |
| 14 | The FREM geometry study checks conditional association and counts coverage over 200 planned repetitions. The increment is a validation calculation. |
| 16 | The posterior calibration study retains unqualified chains in the rank experiment. |
| 17 | The SAEM study has a Gaussian conditional reference. The importance EM study records the final rejected step and the upper bound for stopping. |
| 22 | Aggregate integration compares nested quadrature with independent integration and a nominal visit with a window. |
| 23 | A closed binding reaction supplies an independent solution for checking surrogate screening and the approximate Bayesian computation target. |
| 25 | Decision uncertainty uses a closed form for the truncated oral area, compares per-draw optima and differentiates the optimum at the fitted parameters. |
| 26 | The causal exposure-response comparison counts large risk errors flagged by two overlap diagnostics. Only the ordinary count enters the report. |
| 27 | The 24-person high-variability crossover cells distinguish unsuccessful uncertainty estimation from a completed but unqualified uncertainty calculation. The SIR rule allows zero failed evaluations. |
