# Shape of the observation and individual distributions

From the book root run `python3 examples/shape/check.py --output study` with `mantra` on PATH. The destination must be new. Omit `--output study` for a temporary replay. Each directory contains a built package, fit, fitted package and diagnostics. The script replaces only `scientific_model` with `model` from the fit. Supplying `--source ../mantra` compares the event files, package declarations, held request and generating values with the MANTRA checkout. Use `--record` with that source only after reviewing the changes. The offline build checks the figures against [the recorded values](results.json).

## Latent effects

The two synthetic studies are from MANTRA `validation/random_effect_transforms/fixtures` under the repository [license](../../reference/model-library/LICENSE.txt) and [notice](../../reference/model-library/NOTICE.txt). Study A uses `shash_skew_and_kurtosis` and B uses `shash_kurtosis_only`. Each study contains 150 participants with eight concentrations. Both generators use a Gaussian clearance deviation with SD 0.3 and apply a sinh–arcsinh transform. Study B is a deliberately strong departure chosen to illustrate detection. These examples do not estimate diagnostic power. See `validation/scripts/generate_random_effect_transforms_truth_recovery.py` for the generator and `docs/model-ir.md` for the transformations.

The four sources are `mantra dsl export` of the corresponding identity and declared SHASH or heavy-tail polynomial starting packages. Both fits in each pair use the same records and fit options. The check verifies convergence, denominators and the reported third and fourth standardized moments from the raw modes. The QQ panels use the ordered mode divided by the fitted latent SD at normal plotting positions (rank minus one half) divided by the number of participants. Population quantiles use the fitted law, including the nonlinear map at each quantile. The SHASH screen and reporting rules are in `crates/mantra-engine/src/variability.rs` and `crates/mantra-engine/src/diagnostics/shrinkage.rs`.

## Observation error

The TBS data and model come from `examples/models/transform-both-sides-box-cox`. The [language document](tbs.mantra) uses the fit starts in `example.toml` and a named hold equivalent to `held-lambda.json`. The 192 pairs per fit are individual predictions and observations from the diagnostics. The ribbon maps the central 90% of the stated transformed normal calculation back into concentration units wherever both endpoints exist. See `docs/likelihood-library.md` and `validation/tbs_likelihoods` for the change of variables, reporting limits and support checks. Fit comparisons here do not rerun the library predictive check.

## Figures

Run `python3 examples/shape/figures.py` to check all three drawings or use `--write` to regenerate them. The book gives native diagnostic plot commands below each illustration. A fitted distribution of individual estimates answers a different question from the population quantiles calculated using the model.
