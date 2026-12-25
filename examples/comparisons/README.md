# Worked comparisons

Run these commands from the root of the book with Python 3.10 or later and `mantra` on PATH. Choose unused output directories. Each generator writes the full series for the indicated chapters. The data are synthetic.

```sh
python3 examples/comparisons/oral.py work/oral
python3 examples/comparisons/alternatives.py work/alternatives
python3 examples/comparisons/visits.py work/visits
mkdir -p work
python3 examples/workflow/check.py work/lesson
python3 examples/comparisons/restore.py work/lesson
```

- Chapters 1–13 use `oral.py`. Match each event document to the fit by stem. Compare the two doses, a single erroneous record, sampling times, a deliberately stopped run, an alternative start, the two population objectives evaluated at both estimates, stage transfer and simulations. The original records remain in `examples/oral`. The covariance calculations use the log chart. The last column of the peak-time comparison deliberately omits cross terms.
- Chapters 14–20 use `alternatives.py`. The covariate screen, predictive scores and penalty path use 24 training participants and reserve six. The prior, importance sampling and variational examples use the full oral study. The conditional support calculations use the frozen distribution from `examples/longitudinal` and print one row per history (number of observations, mean, SD, largest weight and reciprocal sum of squared weights). The variational stages reach the budget. Warnings about unavailable ordinary parameter uncertainty for the penalized estimates are expected.
- Chapter 24 uses `visits.py` to compare the matrices from `mantra geometry` with central differences of the analytical oral curve. Each design omits planned visits before analysis. No residual or outcome is used to decide which visits to remove.
- Chapters 28–30 use the six attempts in the workflow example. `restore.py` imports the archive into a separate project called `predictive`, verifies the decision and attempt identities, and adds a simulation of 200 studies. The exported `vpc.svg` is verified against the new figure record. The graphical marks are checked against the book illustration. Project identifiers and the footer depend on the individual exercise.

## Checking the examples

```sh
python3 examples/comparisons/check_oral.py
python3 examples/comparisons/check_alternatives.py
python3 examples/comparisons/visits.py
python3 examples/comparisons/restore.py
python3 examples/comparisons/evidence.py --source ~/mantra
```

Without a directory the workflow check creates a temporary study. The first three checks accept `--arithmetic` for the subset computable without MANTRA. The evidence check without `--source` runs the book calculations alone. With a MANTRA checkout it also checks the following validation reports under `validation/`. These report checks do not rerun the simulation studies.

| Chapter | Validation report | Method description under `docs/` |
| --- | --- | --- |
| 21 | `model_composition`, sequential recovery in the effect-compartment model | `model-composition.md`, sequential modes and the studies by Zhang, Beal and Sheiner and by Lacroix, Friberg and Karlsson |
| 23 | `qsp_vpop`, reserved response and paired 6 nmol intervention | `qsp-vpop.md` |
| 25 | `decision_uncertainty`, continuous and tablet-grid reoptimization | `decision-analysis.md` |
| 26 | `causal_er`, discretization and two-step intervals | `causal-er.md` and `crates/mantra-causal-er/src/run.rs` in the MANTRA tree for the direction of subtraction |
| 27 | `mie_bioequivalence`, counterexamples to alternative reductions | `mie-bioequivalence.md` |

The report numbers are named by study, outcome and comparison so the checks remain useful when the software version changes. The execution examples also draw on `docs/project-contract.md` (analysis fingerprint), `docs/project-guide.md` and `docs/job-contract.md`. Numerical checks record reproducibility separately from human review.
