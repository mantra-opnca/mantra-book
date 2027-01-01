# Plot gallery and worked examples

From the book root run `python3 examples/plots/prepare.py studio` with Python 3 and MANTRA on the search path. Use an unused directory. For one group, append `fit`, `simulation`, `grid`, `exposure`, `draws`, `project`, `decision`, `search`, `frem` or `qsp`. The simulation group also prepares the fit. The [gallery](https://book.mantra.tools/plot-gallery.html) gives the builder and rendering calls to run from that directory. The commands and source groups are in `gallery.py` and `prepare.py`.

## A figure from an empty document

Copy `profile.csv` and `custom.sh` into an empty directory. Run `sh custom.sh > edits.log` there with MANTRA on the search path. This creates a draft, two separate specifications and the two SVGs in [Chapter 31](https://book.mantra.tools/plotting.html#sec-custom-plot). The CSV contains five numeric columns, one row per visit, with a header and Unix line endings. The shell supplies the values to MANTRA. The final document includes all five columns. The script uses no analysis report or Python package.

To calculate the CSV again from the study in the book, copy `summarize.py` to that directory and run `python3 summarize.py ~/mantra-book/examples/oral/events.json`. The percentiles include P01. The optional `python3 custom.py` reads the CSV and writes `python.spec.json` directly. The tests compare all fields with the CLI document except provenance, which names the corresponding authoring script. The offline checks recalculate the CSV. The release checks also compare the two SVGs with fresh exports.

## Inputs

- The oral study in `examples/oral` supplies 30 simulated profiles with six concentrations each. The model, initial values, seed and generating equations are documented alongside the data. The sampling requests, dose decisions, derived metrics, diagnostic requests and project exercise use the same files as the corresponding chapters. The two output traces evaluate one endpoint every 0.05 hours up to 12 hours. The two grid requests differ by a declaration of the three frames.
- The 80-participant example uses the MANTRA validation study in `validation/covariate_plotset`. The generator `validation/scripts/generate_covariate_plotset_fixtures.py` draws the population with seed 380. Weight and sex affect clearance and weight affects volume. The model is `validation/frem/fixtures/base.model.json`. In the book, `frem/search.json` is the study's `covariate-search-request.json`. The other filenames match the source fixtures. See the [covariate analysis](https://book.mantra.tools/covariates.html) for the estimation methods.
- The calibrated system uses the four input documents of MANTRA's `examples/models/qsp-ligand-receptor-signal`. The intermediate ligand protocol is held out. The bars in the fitted view describe a 90% band under the measurement law. The example is a mechanistic simulation exercise.
- The empirical steps and density are computed by `layers.py` directly from the 30 participant maxima. MANTRA validates and renders both specifications. The marker example adds a layer to the native observation profile. The theme patches are book examples. The [plotting chapter](https://book.mantra.tools/plotting.html) explains how to interpret the graphics.

## Verification

Run `python3 examples/plots/check.py --source ../mantra` to check the executable, the source geometry enumeration and the copied inputs, execute the chapter's shell listings in sequence and rebuild every example independently of that chapter run. The exercise includes two fits in a custom plotset, a source override and a check of the original export. A short posterior sample deliberately retains the qualification warning. The native report and exported image can contain new run identifiers at each execution. Numerical checks, layer kinds, table lengths and relationships between digests apply across runs.

Use `--offline` to check the book catalog, figure inventory and published bytes. To replace the published SVGs and interactive HTML after reviewing a change, use `--record` with the source checkout and inspect the diff. Check the print edition and verify that changes in scale or estimates have been carried into the prose. Record the example checks separately from human review.
