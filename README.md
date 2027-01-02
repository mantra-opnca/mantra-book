# Population Modeling and Inference with MANTRA

**This book is a work in progress.** [Read the book](https://book.mantra.tools/) · [Download the working PDF](https://book.mantra.tools/mantra-book.pdf) · [Check chapter status](https://book.mantra.tools/review.html)

This book is a guide to population modeling with MANTRA. It is written for pharmacometricians who would like to use the software and for readers interested in how the estimates and predictions from a nonlinear mixed-effects model are obtained.

MANTRA is a research tool and has not been validated for clinical, diagnostic, or regulatory use.

Chapters are public while they are being written. The notice at the start of each chapter distinguishes the writing stage from scientific review and example checks. The drafts were prepared with AI assistance. The [worked examples](examples/) include evidence notes and calculations that can be repeated using Python alone. The notes describe which checks require MANTRA.

## Local edition

Install Quarto 1.10.18 (including the bundled Typst compiler), Python 3.11 or later and Poppler with `pdftotext`. From the repository root run

```sh
python3 scripts/build.py
python3 scripts/verify.py
python3 -m http.server 8000 --directory .build/html/_book
```

Open [the local book](http://localhost:8000/). The PDF includes drafted chapters and a contents list for the full edition. Pull requests build and check both formats. The main branch deploys the checked output through GitHub Pages.

## Development

[Editorial roadmap](https://github.com/mantra-opnca/mantra-book/issues/1) · [Writing and review](CONTRIBUTING.md)

The book uses [MANTRA v0.1.0](https://doi.org/10.5281/zenodo.25882838). Pages renders the supplied synthetic data and recorded estimates. A separate [release check](.github/workflows/release.yml) verifies the public executables and tagged source, checks for a newer stable release and repeats the analyses. See [reproduction instructions](CONTRIBUTING.md#keeping-the-appendices-in-sync). The [interface checks](CONTRIBUTING.md#interface-checks) also cover R, [PharmPy model edits](https://book.mantra.tools/interfaces.html#sec-pharmpy-fit) and the optional agents.

## Appendices

The [plot gallery](https://book.mantra.tools/plot-gallery.html), [example model library](https://book.mantra.tools/model-library.html#sec-library-index), [command atlas](https://book.mantra.tools/commands.html), [artifact atlas](https://book.mantra.tools/artifacts.html) and [model language atlas](https://book.mantra.tools/language-atlas.html#language-search) have local filters and participate in book search. Each chapter links to relevant entries. The PDF includes a linked command index. See [keeping the appendices in sync](CONTRIBUTING.md#keeping-the-appendices-in-sync) for source checks, the local publication hook and the offline tests.
