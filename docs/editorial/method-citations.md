# Method citation audit

## Scope and placement

Review each chapter and appendix at the point where a reader meets the method. The book uses three kinds of evidence.

- The paper establishes the published idea or calculation. Link to the paper beside that calculation.
- The MANTRA implementation and validation establish what the command does. Specify differences in the objective, approximation, population, estimator or stopping rule where they change the interpretation.
- The book examples establish the reported numerical results on the example data. A method citation alone cannot substantiate those numbers.

The registry lists methods, implementation surfaces and roles separately. A single work can support multiple procedures and a single procedure can cite multiple works. The publication index in [Appendix F](https://book.mantra.tools/notation.html#sec-method-references) includes only credits whose claim and bibliographic record are both verified. Review the claim, locator and supporting passage in `docs/references/methods.json` of the MANTRA source tree. The book exports bibliographic data and roles, without the verification excerpts. The command atlas matches declared commands, options shared across commands and global solver options.

## Where attribution belongs

| Reading | Claims to check |
|---|---|
| Chapters 1–7 | Distinguish a reporting rule from the likelihood for a censored record. Separate a transit input, a matrix exponential and a solver. A simulation of the author's example needs no borrowed attribution. |
| Chapters 8–12 | Distinguish conditional integration, EM, individual mode searches and population optimizers. Credit a local step independently of the global search that calls it. |
| Chapters 13–16 | Check the two Dosne papers by title. Distinguish the dOFV diagnostic from resampling. Separate the residual definition, percentile convention, prediction correction and assessment of variability. |
| Chapters 17–21 | Check which step of posterior sampling or variational inference a source describes. Separate the NUTS tree, the trajectory selection rule and chain diagnostics. Distinguish penalty, prior and selection rule. |
| Chapters 22–25 | Check event likelihoods, delayed entry, recurrence clocks, competing causes and the worked item curves in [the Chapter 22 notes](../../examples/joint/README.md). Distinguish sequential PK/PD methods, propagation of individual uncertainty, aggregate moments, item probabilities, virtual population weights and the design criterion. |
| Chapters 26–28 | Keep the fixed-band ADS example separate from the search for band boundaries. Distinguish a Pareto comparison from optimization against a reference. Check the estimand, the model averaging scheme and the source of each interval. |
| Chapters 29–32 and Appendices A–M | Use command references for implementation details, and cite a scientific method when the appendix supplies the derivation or convention. The instructions for running a program or checking files do not require a scientific citation. |

## Passages checked separately

These chapter links supplement the exported credits. They document specific statements without changing a verification status in the MANTRA repository.

| Passage | Scope of citation |
|---|---|
| [Bellman and Åström (1970)](https://doi.org/10.1016/0025-5564%2870%2990132-X), abstract | Identifiability from system inputs and outputs. The oral example uses the analytical solution. |
| [Hooker, Staatz and Karlsson (2007)](https://doi.org/10.1007/s11095-007-9361-x), abstract | Motivation for conditional weighted residuals. The description of the MANTRA linearization comes from the implementation. |
| [Bergstrand et al. (2011)](https://doi.org/10.1208/s12248-011-9255-z), prediction correction in Methods | Typical prediction at each record, bin median and lower bound in the corrected observation. |
| [Rao (1948)](https://doi.org/10.1017/s0305004100023987), discussion of the efficient score at an assigned value | Screening at a restricted estimate. Check the nuisance adjustment against the screening implementation. |
| [Akaike (1974)](https://doi.org/10.1109/TAC.1974.1100705), criterion in abstract | Twice the parameter count as a penalty on minus twice the maximized log likelihood. The two-compartment comparison is illustrative. |
| [Rabiner (1989)](https://doi.org/10.1109/5.18626), equations 26–27 | State probabilities from the forward and backward variables. |
| [Beaumont et al. (2009)](https://doi.org/10.1093/biomet/asp052), population Monte Carlo importance weights | Weighting perturbations drawn from a population of earlier particles. |
| [Pukelsheim and Rieder (1992)](https://doi.org/10.1093/biomet/79.4.763), abstract | Rounding an approximate allocation to an exact design of fixed size. |
| [Chaloner and Verdinelli (1995)](https://doi.org/10.1214/ss/1177009939), summary | Expected utility as a formulation of the design problem. |

The separate [decision examples](../../examples/planning/README.md) document the sources for ADS and gate optimization. A work still awaiting verification in the registry requires a separate passage check before attribution in the text. An empty credit list alone establishes nothing about originality.

## Maintenance

Follow [the catalog refresh procedure](../../CONTRIBUTING.md#keeping-the-appendices-in-sync). Run `python3 scripts/method_sources.py --source ../mantra` to compare the checked export with MANTRA, and `python3 scripts/verify.py` after rendering. The rendered checks cover links to method entries, search records, publication links in the index and DOI links in the chapters. They establish that both editions contain the links. They do not test publisher availability or replace review of a passage.
