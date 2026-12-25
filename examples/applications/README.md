# Applications

Run `python3 examples/applications/check.py --arithmetic` with Python 3. Remove the flag to repeat the Chapter 24 sampling search and 40 fits with MANTRA on PATH. The synthetic oral study supplies the events. The design generator retains the dose and three sample slots for each participant. The search uses the times, with independent simulated observations for estimation. A common random stream pairs the designs within a replicate.

The numerical checks for the other six chapters cover calculations in the text. They do not repeat the validation studies.

- The joint response examples calculate conditional probabilities, expectations and survival. The MANTRA hidden Markov likelihood and composite score studies distinguish a filtered probability from a state prediction and an expected sum from a tail probability.
- The aggregate integration study checks the two contributions to the variance of an arm mean. The example integrates the oral curve against a standard normal density on two midpoint grids.
- The quantitative systems pharmacology calibration, virtual population and model reduction studies address the distinct tasks of matching targets, selecting a cohort and testing an approximation. The receptor example has an analytical solution.
- The fresh-draw decision study compares search results with product quadrature and evaluation on independent simulated cohorts. The check here uses the reported log moment and two fitted doses.
- The causal exposure-response study compares the discrete-time g-formula with interventional simulation. The script checks two-interval arithmetic and a contrast between reported risks.
- The model-integrated bioequivalence study compares paired exposure metrics with independently calculated analytical profiles. The check here covers averaging, exponentiation and binomial uncertainty. The three-study exercise illustrates denominator handling.
