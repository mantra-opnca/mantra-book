# Chapter 22 results

Run the commands from the book root. The CSV files contain the numeric inputs to [the six plots](../illustrations/joint.py), with one row per study, visit or curve point. The exports retain nine significant digits. The figures use the full set of attempts in each comparison.

~~~sh
python3 examples/joint/results.py --run
python3 examples/joint/results.py --source ../mantra
python3 examples/illustrations/figures.py
~~~

The first check requires MANTRA on PATH. It repeats the small studies in temporary storage. The second compares the plotted estimates with full validation reports in a MANTRA checkout. The last needs only the book. Add `--record` to a results command only after reviewing a change to the analyses. To reproduce an individual SVG use `python3 examples/redraw.py joint-clocks clocks.svg`, substituting the appropriate figure name.

## Recovery studies

- `potency.csv` comes from the effect-compartment Emax rows of `validation/model_composition/reports/sequential_recovery.json`. Each row pairs three fits by replicate. The quantity `omega[pd.ETA_EC50]` is the random-effect variance. The generating value was 0.08. The simultaneous analysis and both sequential stages converged on all 100 datasets. The diagonal represents agreement between estimators, irrespective of the generating value. The full study in MANTRA uses `just model-composition-sequential-full`.
- `visits.csv` comes from `arms.assessed.fits.rows` in `validation/tte_processes/reports/processes.json`. Both parameters are in inverse hours. The circles use MANTRA estimates from the interval likelihood. The study used `AdaptiveGaussHermiteContinuous` with 15 nodes for one random effect centered at the conditional mode and scaled by the inverse square root of the conditional Hessian. The log-hazard random-effect variance was held at 0.6. All 60 fits converged. The independent reference fits both the interval model and a comparison treating detection times as exact. The squares use the latter estimates. The chapter reports the mean of the paired log differences from the two reference calculations. The full study in MANTRA uses `just tte-processes`.

## Examples with the executable

- `clocks.csv` uses the [recurrent event histories](../events/prepare.py) with the total and gap clock models. Each summary uses 200 replicates of four participants under the package parameters, seed 71 and type 7 quantiles. No replication failed. The times used to read the curves include every observed recurrence. Chapter 14 uses a shorter run of 20 replicates.
- `states.csv` comes from `mantra decode` applied to the [count series](../applications/states). The two probabilities refer to the second state, cluster, conditional on the estimated individual effect. Weeks 7 and 8 are missing in the input and absent from the decoded records. The zero at week 12 is observed.

## Item responses

The six-item example in [Appendix K](https://book.mantra.tools/model-library.html#model-irt-adas-cog-reduced) generates the item results. In the MANTRA checkout run `python3 examples/tools/examples.py check --tier full irt-adas-cog-reduced` or use the linked script to retain the output. Use the converged `fit-lbfgs` result for both figures. The model uses `LaplaceContinuous` with a fixed baseline disability variance of one. The pharmacometric application in [Ueckert et al.](https://doi.org/10.1007/s11095-014-1315-5) motivates the structure. The six synthetic items and fitted coefficients describe this example alone.

- `items.csv` contains the logistic coefficients of two binary items and a graded item. The first language cutpoint and two increments give three cumulative logits. The curves in `joint-items` use differences of adjacent cumulative probabilities, including zero and one at the extremes.
- `item-checks.csv` contains the proportion with a naming error, the proportion with a language rating of at least three and the median composite total. The export uses `expected/vpc-nam.json`, `expected/vpc-lng.json` and the series view of `expected/vpc-total.json`. Each comparison uses the same observation schedule. The naming and language checks have separate simulation requests. The language and total checks share the same replicate histories. All 200 replicates contribute to each interval. The change of three points at year three is checked separately in the proportion view.

The exposure and survival analysis in [Lin et al.](https://doi.org/10.1007/s00280-024-04698-w), Table 2, motivates the example with a concentration-dependent hazard. [Crowther et al.](https://doi.org/10.1002/sim.6779), equations 3 and 5, give the association structure and the marginal adjustment for delayed entry. [Amorim and Cai](https://doi.org/10.1093/ije/dyu222) describe the two recurrence clocks in the discussion of event strata. The MANTRA example specifies a parametric hazard conditional on the same random effect across all gaps. [Holford, slide 16](https://holford.fmhs.auckland.ac.nz/docs/time-to-event-principles.pdf), gives the observation likelihoods. [Brock et al.](https://doi.org/10.1186/1471-2288-11-144), page 3, relate all-cause survival to cumulative incidence. The cause 2 calculation in the chapter integrates the hazard of cause 2 times survival under both causes from zero to ten hours.
