# Rebuilding the oral model and running a staged simulation

From the book root run `python3 examples/authoring/check.py` with MANTRA on PATH. The check uses a temporary directory. The oral model and records in `examples/oral` remain unchanged.

The ten transformations in `oral.json` reconstruct the model from an empty package. Compare the semantic hash with the supplied oral model and the typical prediction with the amount calculation in Chapter 3. The direct edit and `variation.lua` extend the same covariance block. The SD argument is on the log scale. Neither edit removes a covariate effect in this example because volume initially equals V. The check compares both packages, tests a wrong unit and expands the source saved in a verified bundle.

`site.py` writes a Lua execution profile for a local staging directory with the executable found on PATH. The direct manager needs no cluster account. The check waits for the exit record and retrieves the bundle. Compare `simulation.json` byte for byte with the local calculation. Bundle identifiers and authoring records differ.

The separate MANTRA Slurm study compares the fitted estimates from four profiles with a direct fit at the execution site. The scheduler evidence comes from `validation/remote_execution/reports/remote_slurm.json`. A local rehearsal cannot test a queue or authentication. The declarations and refusal cases are in `docs/model-authoring.md`, `docs/model-macros.md`, `docs/job-contract.md`, `docs/remote-execution.md` and the MANTRA CLI tests `model_macros_cli.rs` and `remote_jobs.rs`.
