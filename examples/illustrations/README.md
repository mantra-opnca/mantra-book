# Reproducing the illustrations

Run from the root of the book with Python 3.10 or later. The generators use the standard library and the synthetic examples in this repository.

```sh
python3 examples/illustrations/figures.py
python3 examples/illustrations/figures.py --write
```

The first command compares every generated SVG with the committed file byte for byte and checks the chapter reference, registered evidence, SVG title and alternative text. The second command writes the SVGs. Review the differences, the captions and both rendered editions when revising a figure. Run the example checks in [CONTRIBUTING.md](../../CONTRIBUTING.md) to record numerical reproduction separately from scientific review.

- [draw.py](draw.py) defines the shared SVG shapes and colors.
- [foundations.py](foundations.py) covers the event history, observation density, Laplace approximation, search directions, shared effects and profile curvature.
- [inference.py](inference.py) covers adjusted predictions, log scores, importance weights, Gaussian approximations, the penalty path and the forecast errors in Appendix D.
- [joint.py](joint.py) draws [paired estimates, event curves and decoded probabilities](../joint/README.md) for Chapter 22.
- [applications.py](applications.py) covers filtering and smoothing, the two study formats, the exchange experiment, intervention, decision counts, project lineage and job reconciliation.
- [The visual survey](../../docs/editorial/visual-evidence.md) records the scientific purpose and evidence behind each choice.

The generators keep plotted values separate from the underlying study checks. Two plots read rounded results directly from chapter tables. The MANTRA comparison scripts check the unrounded estimates. Diagrams of dependence and execution show selected relationships and ordering. Distances and arrow lengths in these diagrams have no numerical interpretation.
