# Advanced estimation with the oral model

Run `python3 examples/advanced/check.py` from the repository root with MANTRA. Reports and draws are written to a temporary directory. The option `--arithmetic` checks the prior, support transformation and training split with Python alone. The full run checks examples of failure as well as successful evaluations. The MANTRA build is identified in [the oral results](../oral/results.json).

## Population prior and posterior sample

The population prior, posterior sampling and predictive simulation studies distinguish density transformations from reparameterizing an optimization. [The prior](prior.json) specifies all four positive parameters and a one-dimensional covariance. The prior prediction uses seed 20261028. [The two short chains](sampling.json) have inadequate effective sample sizes. Predictions for new participants are included solely to illustrate the draw selection. Reproducing an unqualified run confers no qualification.

## Marginal inference and the mixing distribution

The SAEM validation study separates the stationarity assessment from the reported evaluation. The [importance request](is.json) uses a Student proposal with four degrees of freedom, 1,024 draws per participant and no parameter updates. The fixed point for Chapter 18 is the original model. In Chapter 20 the same evaluation is run independently of optimization at the two returned models. The Louis identity and the ascent rule are discussed analytically.

The nonparametric study distinguishes weight optimization from grid refinement. The [grid request](grid.json) fixes shared parameters, which makes the example particularly sensitive to the original model values. The script binds the sequential request to the actual stage file by digest and compares the final weights with the batch conditional probabilities in all 30 participants. No jump is allowed.

## Variational and penalized estimates

The [individual](vi.json) and [amortized](encoder.json) requests specify the same optimizer, seed, fixed draw count and budget. Both implementations use the Gaussian variational criterion documented for the research stage. The closing estimates have separate simulation errors. Neither run met a stationarity test.

The [size generator](groups.py) calls the [weight generator](../selection/generate.py), adds a deterministic proxy and reserves participants P25 through P30. The [penalty](penalty.json) applies to two single-coefficient groups. The grouped selection study and documentation distinguish a proximal solution, a posterior distribution and a recycled fit. Only the penalized estimate was computed here. The warning about unavailable uncertainty is expected.

## Adapting posterior plots

[Clearance alone](clearance.json) is sufficient for the partial MAP and prior predictive examples. [The correlated block](correlated.json) replaces two separate factors and supplies complete coverage together with the other factors. [The sampler request](sampling.json) specifies the short runs illustrated in Chapter 17.

From this directory run `python3 chains.py sample.json log_CL trace.svg --exp` on the ordinary posterior stage output. Omit `--exp` to stay on the chart. The script looks up a coordinate by name, keeps all chains and uses the recorded retained draw counters. Use only an ordinary stage file with embedded draws. A bundle stores a separate stream. The chapter's overlay of both samplers is drawn from the checked log clearance series by [the comparison generator](../investigations/figures.py).

The [PostRe request](bank.json) uses one population axis and a separate diagnostic scramble. The groups generator supplies training and held-out events. The bank uses only the training participants.
