# Covariates and model selection

Run `python3 examples/selection/check.py` from the repository root to regenerate both examples in a temporary directory. For the calculation with known individual clearances use `--arithmetic`. This requires only Python. To work through the chapters interactively, run `python3 generate.py study` once from this directory. The script creates two files and refuses to overwrite existing files.

## Weight and clearance

The [generator](generate.py) uses the dose and schedule from the [oral example](../oral/). With seed 1452, each person receives an integer weight drawn uniformly from 45 to 105 kg, one draw for log clearance and six independent additive errors. The weight effect is confined to clearance. The regression uses the generated individual clearances before measurement error. The fit uses only doses, weights and concentrations.

The covariate score screening study checks nuisance adjustment against an independent Gaussian calculation. The [screen](screen.json) uses the observed Hessian of `LaplaceContinuous` with two single-coefficient candidates evaluated separately at the null fit. The positive lower bound selects the log transformation for weight. The check verifies the resolved transformation and both exploratory refits. The full random-effects model documentation gives the conditional normal calculation in Chapter 14. No full random-effects model was fitted to these weights.

## Compartment comparison

Chapter 15 uses the original concentrations without weight. The generator adds a single peripheral compartment to the original model with a first-order depot and linear transfer in both directions. Both models have the same distribution for the effect on clearance. The screening and tuning documentation distinguishes candidate enumeration from the rule for selecting an analysis. The discrimination study defines the orientation of the statistic and counts all simulations including failed fits.

The [initial comparison](compare.json) uses the package starting values, the default Riemannian trust-region fit with 30 iterations and a fixed threshold of two on the difference in log scores. The [sensitivity analysis](longer.json) specifies 100 iterations after the failures were observed. Both use seed 738 and the same 20 replicates per generator. The longer analysis reuses the simulations. Adding the counts from both runs would overstate the number of independent studies. The reported intervals are exact binomial intervals for a decision probability given the design and generator.

The check verifies the two fitted objectives and the decision on the observed data, followed by the three outcome counts in every simulation scenario. Near a boundary, convergence and the very small peripheral volume estimate can be sensitive to numerical details. A change to these results calls for checking the fit reports before updating the text.
