# Advanced estimation with the oral model

Run `python3 examples/advanced/check.py` from the repository root with MANTRA. Reports and draws are written to a temporary directory. The option `--arithmetic` checks the prior, support transformation and training split with Python alone. The full run checks examples of failure as well as successful evaluations. The MANTRA build is identified in [the oral results](../oral/results.json).

## Population prior and posterior sample

The population prior, posterior sampling and predictive simulation studies distinguish density transformations from reparameterizing an optimization. [The prior](prior.json) specifies all four positive parameters and a one-dimensional covariance. The prior prediction uses seed 20261028. [The two short chains](sampling.json) have inadequate effective sample sizes. Predictions for new participants are included solely to illustrate the draw selection. Reproducing an unqualified run confers no qualification.

## Marginal inference and the mixing distribution

The SAEM validation study separates the stationarity assessment from the reported evaluation. The [importance request](is.json) uses a Student proposal with four degrees of freedom, 1,024 draws per participant and no parameter updates. The fixed point for Chapter 17 is the original model. In Chapter 19 the same evaluation is run independently of optimization at the two returned models. The Louis identity and the ascent rule are discussed analytically.

The nonparametric study distinguishes weight optimization from grid refinement. The [grid request](grid.json) fixes shared parameters, which makes the example particularly sensitive to the original model values. The script binds the sequential request to the actual stage file by digest and compares the final weights with the batch conditional probabilities in all 30 participants. No jump is allowed.

## Variational and penalized estimates

The [individual](vi.json) and [amortized](encoder.json) requests specify the same optimizer, seed, fixed draw count and budget. Both implementations use the Gaussian variational criterion documented for the research stage. The closing estimates have separate simulation errors. Neither run met a stationarity test.

The [size generator](groups.py) calls the [weight generator](../selection/generate.py), adds a deterministic proxy and reserves participants P25 through P30. The [penalty](penalty.json) applies to two single-coefficient groups. The grouped selection study and documentation distinguish a proximal solution, a posterior distribution and a recycled fit. Only the penalized estimate was computed here. The warning about unavailable uncertainty is expected.
