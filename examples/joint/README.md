# Chapter 21 results

Run the commands from the book root. The CSV files contain the numeric inputs to [the four plots](../illustrations/joint.py), with one row per study, visit or curve point. The exports retain nine significant digits. The figures use the full set of attempts in each comparison.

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

- `clocks.csv` uses the [recurrent event histories](../events/prepare.py) with the total and gap clock models. Each summary uses 200 replicates of four participants under the package parameters, seed 71 and type 7 quantiles. No replication failed. The times used to read the curves include every observed recurrence. Chapter 13 uses a shorter run of 20 replicates.
- `states.csv` comes from `mantra decode` applied to the [count series](../applications/states). The two probabilities refer to the second state, cluster, conditional on the estimated individual effect. Weeks 7 and 8 are missing in the input and absent from the decoded records. The zero at week 12 is observed.
