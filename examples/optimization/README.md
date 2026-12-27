# Numerical optimization and stage transfer

From the book root run `python3 examples/optimization/check.py` with MANTRA on the search path. Add `--source ../mantra` to check the capability matrix and the comparisons cited in the text. The offline check compares the catalog and the text. The live check also compares `mantra optimizers` with `registry.json`, recorded by name with family, status, objective, latent structures and support for selecting a marginal approximation. Inspect any change before revising the corresponding section.

The oral model and all 30 participants in `examples/oral` are common to the runs. In `results.json` each method records the number of iterations, convergence, the reevaluated objective and uncertainty qualification (null if unavailable). The non-centered entry uses the joint optimizer. Each pair under `merit_and_marginal` records the final iteration merit and the reported objective from a separate run, with limits from 1 through 15. The check compares each trace with the matching prefix and verifies the native trace against the raw iteration values.

The four search requests share a seed and bounds on log CL and log KA. The small budgets illustrate the reports. They give different allowances for local fitting. The pipeline check varies the continuation rule and the budgets, retains unsuccessful stages, and compares each second stage to a standalone fit with the exported scientific model in the original package.

## Evidence

- The optimizer catalog and dispatch are in `crates/mantra-fit/src/catalog.rs` and `dispatch.rs`. The joint calculation, trial acceptance, stopping rules and marginal reevaluation are in `joint_simultaneous.rs`. The transport in Riemannian BFGS is specified in `rbfgs.rs`.
- `validation/optimizer_capabilities/reports/matrix.json` tests model features separately. `validation/joint_simultaneous_step/README.md`, sections 6 and 12, gives the paired trust-region control and the per-participant safeguard comparison. The sparse oral case uses 20 replicates per arm. Keep the larger study and the control variants separate.
- `docs/global-start.md` and `validation/global_start` describe the held-out search comparison. The oral requests adapt the small executable cases in `crates/mantra-cli/tests/fixtures/probe_search_*.json`.
- `docs/fit-pipeline.md`, `crates/mantra-fit/tests/fit_pipeline.rs` and the result documents distinguish a finite accepted point from a converged fit. `examples/illustrations/optimization.py` draws the three illustrations. Run `python3 examples/illustrations/figures.py --write` after checking the inputs.
