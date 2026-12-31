# Applications

Run `python3 examples/applications/check.py --arithmetic` with Python 3. Remove the flag to repeat the Chapter 25 sampling search and 40 fits with MANTRA on PATH. The synthetic oral study supplies the events. The design generator retains the dose and three sample slots for each participant. The search uses the times, with independent simulated observations for estimation. A common random stream pairs the designs within a replicate.

The remaining checks in that script verify calculations in the text. The additional exercises below run selected analyses with MANTRA.

- The joint response examples calculate conditional probabilities, expectations and survival. The MANTRA hidden Markov likelihood and composite score studies distinguish a filtered probability from a state prediction and an expected sum from a tail probability.
- The aggregate integration study checks the two contributions to the variance of an arm mean. The example integrates the oral curve against a standard normal density on two midpoint grids.
- The quantitative systems pharmacology calibration, virtual population and model reduction studies address the distinct tasks of matching targets, selecting a cohort and testing an approximation. The receptor example has an analytical solution.
- The fresh-draw decision study compares search results with product quadrature and evaluation on independent simulated cohorts. The check here uses the reported log moment and two fitted doses.
- The causal exposure-response study compares the discrete-time g-formula with interventional simulation. The script checks two-interval arithmetic and a contrast between reported risks.
- The model-integrated bioequivalence study compares paired exposure metrics with independently calculated analytical profiles. The check here covers averaging, exponentiation and binomial uncertainty. The three-study exercise illustrates denominator handling.

## Running the additional studies

Run the shell examples in Chapters 22, 24 and 26–28 from the root of the book. The directories contain synthetic teaching inputs, without fit reports. Run `python3 scripts/check_practice.py` to execute the examples in fresh directories and compare the results against the reported counts and estimates.

- `states` takes the P00 profile from the MANTRA hidden Markov likelihood validation study. The simplified exercise retains the missing weeks and uses the supplied population estimates.
- `binding` uses the first-order relaxation equation in Chapter 24. The two rates have the same limiting occupancy. The endpoint reads the dimensionless state of an affine differential equation. Each trajectory is compared with the analytical solution.
- `amount` uses the shared area criterion in the MANTRA decision validation study with the book model, event history and four example amounts.
- `causal` uses the synthetic dose study and imputation request from the causal exposure–response validation. It checks the contrast and positivity findings. The four draws per subject illustrate the command, with statistical uncertainty switched off.
- `crossover` uses the synthetic 24-participant study in the MANTRA model-integrated bioequivalence validation. The independent between-participant covariance request, paired scenario and shared occasion effects are part of the example. The check repeats the fit and the 1,000-draw population comparison. The other calibration cells in Chapter 28 come from separate validation studies.

These exercises concern numerical interpretation. They give no clinical recommendation or regulatory determination.
