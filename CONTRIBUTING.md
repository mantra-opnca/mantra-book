# Writing and review

Start from the chapter issue in the [roadmap](https://github.com/mantra-opnca/mantra-book/issues/1). Chapter order, titles, stages and issue numbers are in `contents.json`. Use stable section IDs. The HTML book lists every section. The PDF includes the body once a chapter leaves the Outline stage.

## Writing

Read the [book writing guide](docs/editorial/writing.md) before drafting or editing a chapter. It covers voice, examples, evidence, evergreen wording and the final editorial checks.

See the [visual survey](docs/editorial/visual-evidence.md) for the purpose and evidence behind the figures. The [Python illustration generators](examples/illustrations) run during the build and compare the generated SVGs against the published files.

## Scientific review

The stage (Outline, Draft, In review or Complete) is independent of approval. A human reviewer reads the chapter, verifies the evidence and considers the interpretation. Only the owner or a scientific reviewer explicitly added by the owner to `approved_reviewers` in `reviews.json` can sign off. Changes to that list and the verification code require owner review.

1. Run `python3 scripts/reviews.py` on the exact version read. Each digest covers the chapter key, title, text and registered dependencies. Register each new chapter's examples, evidence and figures in the `evidence` list in `contents.json` and add a regression test.
2. From the reviewer's GitHub account, comment on the chapter issue with exactly `I approve the scientific content of KEY at DIGEST.` replacing both placeholders. An automated agent must never post this statement.
3. Record the numeric comment ID (from the comment link) under the chapter key in `reviews.json` → `comments`. The build reads the public GitHub comment, checks the account, issue and digest, and reports the last edit date. Retain earlier comments as history. Withdraw an approval by removing its ID from this file.
4. Verify the notice in the chapter, index and PDF. Any change to reviewed content flags a new review. A change to the shared theme alone leaves the review intact. A missing or invalid linked comment fails the build.

Keep review and execution records separate. After changing study files, repeat the analysis, review the output, regenerate the figure and run `python3 scripts/check_examples.py --record` with a compatible MANTRA executable. Only the example checks are updated. The book has no dependency on a checkout of MANTRA.

## Keeping the appendices in sync

The Pages render uses recorded inputs. The executable checks use [reference/release.json](reference/release.json). Prepare the cache with Python 3.11 or later, Git and the GitHub CLI. Install `jsonschema` in the Python environment for the example harness.

~~~sh
python3 scripts/release.py latest
python3 scripts/release.py install
python3 scripts/release.py verify
python3 scripts/check_examples.py
sh hooks/pre-push
~~~

The installer downloads the platform CLI and terminal interface, verifies the published checksums before execution and selects the tagged source and the three public submodules at the recorded revisions. The default cache is `~/.cache/mantra-book/<tag>`. Set `MANTRA_BOOK_CACHE` to change the parent directory. An explicit `MANTRA_SOURCE` or `MANTRA_BIN` must also match the pin. Keep the source checkout clean. The checks leave development builds and the upstream example checks alone.

The scheduled and manual release job checks the latest stable tag. On a change, inspect the release assets, tag commit, citation and checksums before changing the pin. Update installation text and the numerical record with the same release. The offline render can still reproduce the archived edition. The local hook checks the pinned environment without a network request. Use `python3 scripts/release.py run sh` for a shell with the verified tools and source selected. Run the maintenance commands below in that shell.

The [method citation audit](docs/editorial/method-citations.md) records chapter coverage and supporting passages. Appendix F and the command atlas share `reference/methods.json`. The export includes only verified credits with verified bibliographic metadata. Review the passage, contributor role and differences in MANTRA before citing a method in a chapter. For an independently checked citation, record the source and scope in the chapter or example notes. A citation in the book confers no approval on the MANTRA registry. Assign new verified methods to a topic in `scripts/method_sources.py`. Check the HTML anchors, search results and PDF links after rendering.

Run `hooks/pre-push` before publishing from the maintainer checkout. To enable this as a local Git hook when no pre-push hook is installed, copy the executable to the hooks directory reported by `git rev-parse --git-path hooks`. If an existing hook is present, integrate the check without replacing the original hook.

From the book root in the verified shell, use the following commands.

~~~sh
python3 scripts/catalog.py --source $MANTRA_SOURCE
python3 scripts/catalog.py --source $MANTRA_SOURCE --refresh
python3 scripts/method_sources.py --source $MANTRA_SOURCE --refresh
git diff -- reference/
python3 scripts/test_atlas.py
python3 scripts/check_examples.py --record
python3 scripts/build.py
python3 scripts/verify.py
~~~

Use the refresh command only after reconciling differences. Inspect the proposed public metadata, especially free text from the CLI. The collector excludes host and build metadata. Never stage the raw catalogs or private inputs. The help excerpts are reference material drawn from the executable. Edit the source of the help for substantive changes. Keep the worked explanations in the book.

Public CI requires no private credentials. It checks the snapshot digest, typed document links, shell examples, evergreen language, appendix dependencies, chapter links, command and argument anchors, search entries and rendered PDF. Its tests deliberately change a default, remove an option and a schema and add a nested command. Only a build with MANTRA can detect an upstream change absent from the snapshot. Refreshing evidence invalidates any approval of the earlier revision.

## Worked commands and figure instructions

Register every captioned figure in [the recipe file](examples/figures.json) by SVG stem. Include the relative path to the Python generator, a short explanation of the data, and runnable commands for the corresponding MANTRA analysis or plot where available. Explain differences in the quantities plotted. For a conceptual diagram state which relationships are assumed. The HTML and PDF instructions and command atlas backlinks use this record.

The ordinary build checks coverage, command spellings, figure anchors, alternative text and published assets. The full example check also runs [the worked commands](scripts/check_practice.py) in disposable copies of the examples. Run `python3 scripts/check_practice.py --figures` with MANTRA on the path to repeat every recipe and verify every redraw before publication. Run `python3 examples/redraw.py --help` for the list of names. New runs of the project VPC compare graphical marks and retain fresh provenance.

## Interface checks

The example suite runs both oral fits, checks the TUI and result documents, and tests a standalone agent offline. With both R packages installed and a prepared agent checkout, also run the following command from the book root. Omit either optional argument to test the other interface alone.

~~~sh
python3 examples/interfaces/check.py --r --agents $MANTRA_SOURCE/agents
~~~

This compares the R results to the CLI output byte for byte and checks a pending and an accepted proposal through the diagnostics specialist with the stub provider. No provider credentials are required. Check warnings about differing catalogs before relying on a wrapper. For updates to the agent documentation, compare the command lists and provider settings with the specialist definitions and the agent guide in the agent checkout.

The [PharmPy study](examples/adapter/README.md) runs under the Python interpreter in `$MANTRA_SOURCE/adapters/pharmpy/.venv` or the interpreter named by `MANTRA_PHARMPY_PYTHON`. The local pre-push hook and appendix checks repeat the translations and MANTRA fits when that environment is present. Without it, the offline calculation still runs and `--record` leaves the example records for Appendices H and I untouched.

## Reviewing scientific guidance

`scripts/guides.py` assigns each Markdown guide to a primary chapter or gives the reason for treating it as engineering material. Run `python3 scripts/guides.py $MANTRA_SOURCE` to identify changed guides and worked requests. Review the implementation and the validation results for the affected chapters. A closed issue or a proposed feature alone does not establish support. Update the assignments for added or retired guides and use `--refresh` only after checking the text and examples. Inspect the diff in `reference/guides.json`. The hashes detect changes and do not certify coverage or human review.

Run `python3 examples/pbpk/check.py --source $MANTRA_SOURCE` to exercise the six PBPK commands and compare the illustrative documents with the source examples. The example script `examples/pbpk/run.sh` runs from a clean copy of that directory and writes a new `results` directory. To rebuild the paired concentration panels from a changed simulation run `python3 examples/pbpk/profile.py --sample --write` from the book root. Inspect the change to the time grid, both axes and the endpoint definition before updating the example records.

## Maintaining the example model library

Each section in `examples/models/catalog.toml` supplies an ordered list of models. Appendix K derives the entries from the example manifests, packages, records, workflow definitions, recorded numerical results and native SVGs. The short interpretation for each model belongs in `reference/library-notes.tsv`. Check the study design, scientific claims and limitations against the README and results before changing that text. A source checkout is needed for regeneration and replay. Public CI checks the saved index, shell syntax, drawing digests, search records, HTML anchors and PDF targets without credentials.

~~~sh
python3 scripts/model_library.py --source $MANTRA_SOURCE
python3 scripts/construction.py --source $MANTRA_SOURCE
python3 scripts/model_library.py --source $MANTRA_SOURCE --refresh
git diff -- reference/
python3 scripts/test_library.py
python3 scripts/model_library.py --source $MANTRA_SOURCE --replay one-compartment-iv-bolus
~~~

The book pre-push check and a local render with MANTRA source run the construction check. Use the release shell above. It runs the published listings in temporary directories with only the declared non-package inputs. It compiles both versions, compares semantic hashes and compares the complete JSON documents including child packages and the site comparison. It never calls the MANTRA example checker, fits a model or writes to the MANTRA checkout. Public CI verifies the saved listing digests, CLI vocabulary, shell syntax, downloads and links without running MANTRA.

The fitting documents follow each population `fit` workflow. Run `python3 scripts/studies.py --source "$MANTRA_SOURCE" --replay` to check original and changed parameters, hashes, requests and the numerical summaries under the tolerances declared by each library example. The source files and events in each archive are checked against `reference/studies.json`. The supplementary QSP workflow uses a separate command. Run the study generator with `--refresh` after a reviewed library change, then inspect each new workflow and replay the fits. The book render checks the inventory and downloads even when offline.

Run the refresh command only after inspecting a reported difference. Review trusted `build.sh` files before refresh because refresh executes them with a command recorder in temporary storage. Check each expanded command in `reference/construction.json`. For a model without a library script, supply the command arguments in `examples/library/<slug>.txt`, one invocation per line without the executable name. Shared steps, input files and package metadata belong in `scripts/construction.py`. Keep the construction decision for each entry in `examples/library/decisions.tsv`. The saved listing digests are written only after the reconstructions pass. Check `docs/model-authoring.md` when investigating capability labels outside the semantic hash.

Review obsolete drawings separately. The checker refuses unknown example types and requires a note for each model. The pre-push guide check and local render compare the saved index with the MANTRA checkout, including input, README, expected report, generator and workflow changes. Build the release executable before replay. Use the MANTRA Python environment with jsonschema, NumPy and SciPy. Omit the model name after `--replay` to run the full library. The replay executes the documented shell recipes in temporary storage and uses the MANTRA harness to check the declared report fields. Expected refusals require a matching exit code and diagnostic. Any difference in the SVG is a failed comparison, including a difference in metadata. Investigate each difference before refreshing the source evidence.

The structural view uses `mantra model show --view map --format json` and the native SVG from `mantra plot model-map`. With a source checkout the library check regenerates the maps, compares the SVG digests and reads the endpoint laws from the packages. Refresh through `scripts/model_library.py --source $MANTRA_SOURCE --refresh` and review the changes in `reference/model-views.json` and `reference/model-views/`. Check removals and transfers against the relation ledger and preserve derivative dependencies as such. Review `scripts/endpoint_laws.py` against the likelihood library and the model-specific README when a binding changes. Public CI checks map identity, nodes, relation cells, endpoint coverage, figure digests and links in both editions.

Check the primary fit table against the package parameter order, workflow starting values and recorded results. Held labels come from the request, including the nested QSP request. Only named standard errors can be joined to a parameter. Check the lower triangle of each random effect block separately. Each model has a stable `#parameters-<slug>` link in HTML and the PDF. The library tests require a complete table that opens with the model and a separate variance table for each block.

The book example suite excludes this separate replay. Appendix K identifies recorded results without granting a chapter-wide reproduction or human-review label. Recheck the specific limitations in `scripts/library_page.py` when refreshing the evidence.
## Checking feature coverage

Run `python3 scripts/test_coverage.py` from the book root. The render and the source checks in the pre-push hook run this test. Use `python3 scripts/catalog.py --source $MANTRA_SOURCE` to compare with a local executable. The offline check compares the committed catalog, optimizer registry and method credits against `reference/coverage.tsv`. Each command has an atlas destination and a record of whether the CLI spelling or R call appears in chapter source. A reference entry can be appropriate for a routine operation. A mention alone says little about how well a method is explained.

When a command, argument, allowed value, document, method or optimizer changes, review the affected chapters before updating the coverage record. A catalog refresh alone leaves the check failing. A new scientific choice needs an explanation of what is calculated, a worked interpretation, and a citation where applicable. Record the chapter, stable section anchor and distinguishing terms in `reference/lessons.tsv`. Keep the example or figure with the lesson. Include a result or failure condition that separates the calculation from a passing reference. Entries are checked inside the named section, independently of generated navigation and command help.

~~~sh
python3 scripts/coverage.py --propose > /tmp/mantra-book-coverage.tsv
diff -u reference/coverage.tsv /tmp/mantra-book-coverage.tsv
~~~

After checking each difference, copy the reviewed rows into `reference/coverage.tsv` and rerun the tests. For changes to paired analyses, follow [the reproduction notes](examples/worked/README.md). Run `python3 scripts/check_examples.py --record` after checking the results. These checks make no judgment about scientific approval.

## Checking the library language documents

Run `python3 scripts/construction.py --source $MANTRA_SOURCE` from the book root with the release binary available. Every entry and each package in `construction.EXTRA` goes through the independent CLI reconstruction and a DSL build. The check repeats the export, compiles the checked-in text in isolation, and compares both the model and canonical package hashes with those of the JSON and command-built packages. The source check also compares the command-built and supplied JSON after parsing. An omitted empty list can be equivalent under the canonical grammar.

Use `python3 scripts/model_library.py --refresh --source $MANTRA_SOURCE` to refresh the sources and evidence after reviewing changes. Check the diff under `examples/library/dsl` and `reference/construction.json`. Remove obsolete listings only after accounting for the corresponding packages. An unrecognized export error stops the check. When MANTRA explicitly refuses a representation, record the exact diagnostic fragment and a short explanation under the pair of library slug and package filename in `construction.UNAVAILABLE`. A successful export or a different error then requires review. The site and PDF name any such limitation. Never grant an exception for a successful build with a different hash.

The source checks use temporary working directories. Public CI validates the inventory, file digests, rendered sources, search records, PDF links and downloads without needing a MANTRA checkout.

## Maintaining the model language atlas

Compare `mantra dsl reference` with `reference/language.md` and the MANTRA guide `docs/model-text-reference.md`. All three must agree. Review changes to the reader before updating the snapshot and running `python3 scripts/guides.py $MANTRA_SOURCE --refresh`. Map each grammar group in `reference/language-topics.tsv` and each diagnostic in `reference/language-diagnostics.tsv`. Put common schema forms outside the generated vocabulary in `reference/language-basics.tsv`. Keep entry keys stable so links from saved searches and library listings continue to work.

Choose a library example that uses the declaration. The atlas takes excerpts directly from the checked sources. Check the covariance example in `examples/translation` against the printed explanation and run `python3 scripts/check_examples.py --appendices --record` after reviewing the results. Build and verify both editions to check the links and search records.

Every syntax entry needs an excerpt and a field guide in `reference/language-values.txt`. Describe the role of each name, the units or scale, literal punctuation, alternatives and how the number of values is determined. Sections prefixed with a plus sign supply shared fields. Keep machine templates in the source checks. Use complete models from the library or `examples/translation/atlas` for excerpts. For an export, keep the first-line MANTRA source path so the pre-push check can reproduce the file. Include each new file in the appendix evidence list.

The hash for each entry in `reference/language-rules.json` covers the source heading and accepted forms. A new or changed row stops the check even after a reference refresh. Compare the old and new forms, update the field explanation and example, then copy only the reviewed hashes from the error. Exercise constraints that a successful example cannot distinguish with rejection tests in `verify_examples`. The book checks example builds in temporary directories without modifying the MANTRA fixtures.

For literal field names in an excerpt, put the explanation in the entry or link to a shared definition through `RELATED` in `scripts/language_atlas.py`. Distinguish whole rows from clauses and explain defaults and incompatible choices. The check looks for the field name in the local or linked text. Review the meaning separately. Keep the model event examples aligned with `scripts/language_events.py`, which compares the rule schema and the actual event traces, including events beyond follow-up.

### Artifact field guides

`python3 scripts/catalog.py --source $MANTRA_SOURCE` compares the field guides with the installed document reader and checks the sample documents. `--refresh` also regenerates `reference/artifact-fields.json`. Review the diff, including alternatives, conditional requirements and defaults. Every key must occur once in `reference/artifact-topics.tsv`. Add short explanations for fields needing interpretation in `reference/artifact-notes.tsv` and checked examples in `reference/artifact-examples.tsv`. The HTML directory, search records and compact PDF directory use these files. The sample documents illustrate values without supplying defaults.

Run `python3 examples/records/check.py` to exercise the data binding workflow. The authoring script and chapter listings are checked together.

## Plotting chapter and gallery

The [plotting exercises](examples/plots/README.md) use the same builder calls for the gallery and the chapter. The offline build checks every plot builder, option signatures, figure files and all sixteen layer geometries. With a source checkout the guide check compares the geometry enumeration and validation inputs and runs the examples with MANTRA. Keep a changed visual alongside the request or plotting code that produced it. A new builder needs a gallery entry with an input group, a command, an interpretation and a checked export. A new option requires review of the affected entry and chapter. `python3 scripts/verify.py` checks each gallery anchor, search entry, enlargement, alternative text, PDF link and return link from the command atlas.
