# Sampling designs and decisions

All subjects and measurements are synthetic. The targets and cutpoints serve a numerical exercise.

Run `python3 examples/planning/check.py` from the book root with `mantra` on the search path. Use `--offline` for the analytical checks alone. Adding `--source /path/to/mantra` compares both schedules in `studies.json` with the full simulation study. To update the two extracts after reviewing changes, add `--record` to the live command with the source path. Regenerate the drawings with `python3 examples/illustrations/figures.py --write`. Each caption links to a recipe for one figure.

## Sampling under a reporting limit

The model, event template and short request follow `validation/scripts/censored_design.py`. Run `mantra design-sampling model.json events.json limits.json --threads 1 --output sampling.json` here. This calculation uses a single start, four iterations and 64 virtual subjects. The stopping reason is part of the check. The three observation values in the event template mark sampling occasions. The expectation comes from virtual responses. The check also changes the search operator to one that ignores reporting limits and requires a refusal.

The figure uses the cells with a target fraction of 0.30 in `validation/censored_design/reports/censored_design.json`. The full calculation uses 256 virtual subjects, four starts and 200 simulated studies per design. Run `just on-demand censored-design` in a MANTRA source checkout to regenerate the study. The schedules, counts and log clearance coverage come from the same cells. The limit applies in every refit including the schedule chosen without a limit. See `docs/observation-limits.md` and `docs/experimental-design.md` for the score calculation and diagnostics.

## Decisions

The allometric example uses `decision_oral` inputs and `band_dp` from `validation/decision/fixtures` and the Pareto request from `validation/decision_multiobjective/fixtures`. The check compares every feasible pair directly to recover the front, then reconciles the total squared error of the four bands with the reported root mean square.

The single-dose example uses `positive_initial.model.json` from `validation/geometric_uncertainty/fixtures`, `fixtures/one_compartment_oral.events.json` and `validation/simulation/reports/parameter_uncertainty_source.json`. The requests `continuous.json` and `discrete.json` correspond to `reoptimize_continuous` and `reoptimize_discrete` in `validation/decision_uncertainty/fixtures`. The book adds `squared.json` to evaluate the same grid with mean squared log error. The check integrates the oral solution independently for every parameter draw and compares each loss, amount and mean regret with the reports. See `docs/decision-analysis.md` for the decision rules.

## Accurate dose selection

[Zou et al. (2025)](https://doi.org/10.1007/s40262-025-01542-z) give the group loss in Equation 1, the re-estimation and dose ratio in Sections 2.5–2.6 and power by group in Section 2.8. The MANTRA analogue uses a synthetic model. In a MANTRA checkout, `validation/pediatric_ads/fixtures/full/reference.request.json` specifies the grid and fixed groups. The full study uses `just pediatric-ads-full`. The smaller `just pediatric-ads` run uses a different population and trial count.

Run `python3 examples/planning/check.py --offline --source /path/to/mantra` in the book repository to recount successes in `validation/pediatric_ads/reports/full/workflow_full.json`. The check counts failed fits in every denominator. It compares accuracy in the lightest group with simultaneous accuracy across the six groups.

## Pareto comparisons

[Tandar et al. (2026)](https://doi.org/10.1007/s40262-026-01714-5) describe the preliminary grid and the reference choice in the methods discussion of gate optimization and the combination antibiotic example. The illustration uses two group errors and exact enumeration. The continuous search in `docs/decision-analysis.md` uses epsilon constraints. The check applies the reference comparison to the recorded grid, with the full precision of the objectives.
