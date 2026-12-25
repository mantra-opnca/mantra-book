# Population Modeling and Inference with MANTRA

**This book is a work in progress.** [Read the book](https://mantra-opnca.github.io/mantra-book/) · [Download the working PDF](https://mantra-opnca.github.io/mantra-book/mantra-book.pdf) · [Check chapter status](https://mantra-opnca.github.io/mantra-book/review.html)

The book develops a population pharmacokinetic model from individual dosing and sampling histories through estimation, model evaluation and experimental design. The first chapter uses simulated concentrations to illustrate how an individual prediction depends on observations from the rest of the study.

Chapters are public while they are being written. The notice at the start of each chapter distinguishes the writing stage from scientific review and example checks. The drafts were prepared with AI assistance. The [evidence note](examples/oral/) distinguishes calculations that can be repeated using Python alone from estimation using MANTRA.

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

The public build uses the supplied synthetic data and recorded estimates. It does not run MANTRA. With a compatible executable on PATH, run `python3 examples/oral/check.py` to repeat the fit.
