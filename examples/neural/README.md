# Neural ODEs and device execution

From the book root run `python3 examples/neural/check.py` with MANTRA on PATH. The check writes temporary packages, simulates both doses and verifies the reported estimates, uncertainty and stopping rules. Add `--cuda` on a machine with the CUDA backend to require actual device work and compare the five-step variational result byte for byte. Timing is machine dependent. The default test runs on the host.

For the [worked analysis](https://book.mantra.tools/high-dimensional.html#sec-high-dimensional-5) generate the files with `python3 examples/neural/models.py work/exchange`. The [correction exercise](https://book.mantra.tools/technical-reading.html#sec-network-design) adds a second network with the CLI. The script `attach.py` binds the two calls to the derivatives. The study design has zero placeholders for scheduled measurements. Use only the file produced by `observed.py` for estimation. All measurements are synthetic. The two-dose prediction exercise uses missing records and no residual error. The dense layers are specified explicitly so that adding the derivatives gives an independent check of the mass balance.

`predictions.json` stores the central amounts in mg rounded to six decimals for the 5 mg and then the 100 mg dose at 0.5, 1, 2, 4, 8, 12 and 24 hours. The figure reads these arrays. A standard-library RK4 calculation with a 0.005 h step checks both trajectories in `--arithmetic` mode without MANTRA. Run `python3 examples/redraw.py neural-exchange copy.svg` to reproduce the book figure.

## Evidence for the comparisons

These benchmarks are separate from the synthetic exchange exercise. The book uses the following study identifiers and fields so that a change of source location does not change the meaning of the comparisons. Add `--source PATH_TO_MANTRA` to check the cells against a MANTRA checkout.

- `validation/neural_inference/README.md`, known elimination, 337 weights. Compare the two BFGS rows at the same iteration budget, including failure counts, processor seconds and peak MiB. In the theophylline experiment compare the EB-VAE at both training lengths and the two-compartment model using conditional-mode forecasts on the same splits. These are MANTRA validation analyses. The split design is credited there to [Baaz et al.](https://doi.org/10.1002/psp4.70280).
- `validation/accelerator_g3/reports/crossover.json`, case `neural-w32`, workload `importance`, 32 subjects and 64 or 1,024 draws. Use the two elapsed times, cold and warm ratios, solved counts and byte checks. The protocol compares the whole command with and without device startup on a single workstation. The recorded times describe that experiment alone.
- The implementation references are the network and model grammar guides, the execution contract under CUDA and the command outcome reference. The book checks digests of these inputs alongside the CLI catalog.
