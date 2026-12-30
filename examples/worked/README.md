# Paired analyses

From the root of the book repository with MANTRA on PATH, run

~~~sh
python3 examples/worked/run.py study
cd study
~~~

Choose a new directory. The driver prints every command and leaves inputs, generated requests, reports, checkpoint directories and expected refusals together. Run individual commands from this directory with fresh output names. To repeat the numerical checks from the repository root use `python3 examples/worked/run.py --check`. Use `--source PATH` to check the copied fixtures against the MANTRA tree. The checks use temporary directories and never update a MANTRA validation report. The SVG generator reads `results.json`. Run `python3 examples/worked/figures.py` to compare all four illustrations.

## A bound on population clearance

The two fits use [the oral model](../oral/model.json) and [the 30-participant event document](../oral/events.json). The bounded fit also reads [bounds.json](bounds.json). The separate file `inputs/oral_distance.model.json` belongs to the geometric observation law and the small-study example.

The model declares CL positive. The parameter domain determines the transformation in `crates/mantra-model/src/lib.rs` (`coordinate_label`). The conventional step takes the chart labels in `crates/mantra-fit/src/conventional_trust_region.rs` and looks up the supplied string in `crates/mantra-fit/src/chart_box.rs` (`coordinate_index`). The driver checks the reported chart and label, rejection of the natural parameter name, and agreement after changing the identifier to `log_CL` and the bound label to `log_log_CL`.

## Evidence by analysis

The oral study, priors and first pipeline stage come from `examples/oral`, `examples/advanced` and `examples/estimation` in the book. The conversion uses a fictitious substance. The following paths refer to MANTRA. The synthetic examples and fixtures are distributed under the [license](../../reference/model-library/LICENSE.txt) and [notice](../../reference/model-library/NOTICE.txt). Study names identify the scientific comparisons independently of a release number.

| Analysis | Evidence and adaptation |
|---|---|
| Conversion, composition and exchange | `docs/unit-definitions.md`, `docs/model-composition.md`, `validation/model_composition/fixtures` and `docs/exchange.md`. The oral export deliberately accepts losses. |
| Random effects and shrinkage | `validation/iov_lumped_eta/fixtures`, `fixtures/one_compartment_iv_bolus_group_*` and `crates/mantra-cli/tests/diagnostics_group_occasion_cli.rs`. Compare fitted occasion effects separately from diagnostics at supplied parameter values. |
| Geometric residuals and covariance dimension | `docs/geometric-residuals.md`, `validation/geometric_residuals/fixtures` and `docs/population-priors.md`. Select P01, remove the fitting request for the first table and match KA spelling for the loss. The normalized law uses a different package. |
| Simulation and process noise | `validation/model_events/fixtures/platelet.model.json` and `validation/scripts/model_events_platelet.py`. Truncated simulated schedule with daily observations, seed 20. `validation/differential_classes/slices/sde` supplies both oral noise files. |
| Point audit and Gaussian objectives | `crates/mantra-cli/src/evaluate_point_cli.rs`, `docs/lower-laplace.md` and `validation/prior_moment_gaussian`. The three evaluations share the oral start. |
| Bounds, solver and recovery | `docs/conventional-trust-region.md`, `docs/execution-contract.md`, `docs/extended-inference.md` and `docs/fit-pipeline.md`. Compare draw digests across thread counts. The short chains illustrate recovery only. |
| Visit boundaries | `docs/segmented-iov.md` and `validation/segmented_iov/fixtures`. The continuous request replaces the discrete request. |
| Longitudinal and baseline FREM | `docs/frem.md`, `validation/frem/longitudinal/fixtures` and `examples/models/frem-covariates`. Files with the prefix `base.` are the baseline example. Change row 5 alone in the trajectory study. |
| Discrimination | `docs/model-discrimination.md` and `validation/model_discrimination/fixtures`. Read the effect scenario in the 12-subject design. |
| Binding | `fixtures/reactions/binding.model.json`, `validation/scripts/qsp_vpop.py` (cohort protocol, trajectory and Saltelli designs) and `crates/mantra-cli/tests/qsp_vpop_cli.rs` (continuous maximum). The peak calculation changes the named quantity on both designs. |

`results.json` contains the numbers compared on a rerun. For the two fitted representations and the bounded fit the pair gives clearance and objective. The conditional evaluations give the effect, conditional negative log density, first and second derivatives and population objective. Quantile triples give the 5th, 50th and 95th percentiles. The Sobol pairs give first-order and total indices in the axis order of `sobol.json`. The driver also checks all original rows under grid augmentation and the lowered predictions to an absolute tolerance of $10^{-10}$.

The effect-function comparison in Chapter 20 uses the full study in `validation/library_on_bank` and the recovery and failed-bank counts in section 14 of `docs/effect-discovery.md`. The paired driver does not repeat that study.
