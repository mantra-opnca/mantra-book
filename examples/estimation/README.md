# Population estimation in the oral study

The inputs are the [oral model](../oral/model.json) and [210 records](../oral/events.json). All 30 participants provided six concentrations. The fixed parameter evaluations use the starting values in the model file. The optimizer comparisons each start from that same file. Only the two-stage example transfers estimates.

## Independent calculation for Chapter 8

Run `python3 examples/estimation/integrate.py` from the repository root. The script requires only the Python standard library. For a given log clearance deviation, the calculation multiplies six independent normal densities for the concentrations by the normal density of the deviation. The predictions use the analytical solution for a single oral dose. Integration with equal intervals of width 0.002 from −2 to 2 gave a negative log likelihood of 107.922954. Halving the width and extending the range to ±3 gave the same result to six decimal places. Both calculations concern P01 alone.

The MANTRA study of adaptive Gauss-Hermite quadrature specifies the mode, scaling and tensor grid. The study of endpoint contributions distinguishes the data term at the joint mode from the shared terms. The oral example checks the one-dimensional grid against direct integration and reconciles the endpoint and shared terms for `LaplaceContinuous`. No multidimensional accuracy claim follows from this comparison.

## Reproduction with MANTRA

Run `python3 examples/estimation/check.py` with the MANTRA executable on the search path. The script makes a temporary copy for the change in typical clearance. Seven nodes per dimension are used for `AdaptiveGaussHermiteContinuous`, centered at the conditional mode and scaled by the lower Cholesky factor of the inverse observed conditional Hessian. Read the objective name in the report when interpreting the per-participant field `laplace_nll`, which also holds the result of quadrature.

- **Chapter 9.** The chart invariance and stopping policy studies distinguish changes in coordinates, trial steps and termination. The script compares five fits on one thread, including both fits that exhausted the iteration budget. Iteration counts describe these runs and can be sensitive to arithmetic near a stopping threshold.
- **Chapter 10.** The first-order Gaussian study specifies the marginal covariance after linearization. The fitting pipeline documentation defines estimate transfer and the conditions for reporting an authoritative stage. The [request](pipeline.json) and the check identify the objective, convergence and clearance at each stage. The occasion and mixture examples in the text are algebraic illustrations.
- **Chapter 11.** The conditional mode and Hessian studies distinguish agreement between starts from positive definiteness at the retained mode. The saddle audit study includes stationary points of known curvature. In the oral study the check inspects an unsuccessful trust-region trial and a separate audit with the unit reference metric. No escape step was needed. The oral fit alone provides no test of recovery from a saddle.
