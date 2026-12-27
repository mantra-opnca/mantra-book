# PharmPy model edits and MANTRA fits

The exercises in Appendices H and I use the simulated oral study. MANTRA supplies the executable and the optional `adapters/pharmpy` checkout supplies the Python environment. From the book root, with the adapter environment prepared and `mantra` on the search path, run

~~~sh
uv run --no-sync --project ../mantra/adapters/pharmpy \
  python examples/adapter/study.py work/adapter
~~~

The directory must be new. Omit the directory to run in temporary storage. With an independent installation, use the Python interpreter containing `mantra_pharmpy`. The example checks the unedited package, a fixed absorption rate and an additional peripheral compartment. The structural comparison begins with the unedited model. It deliberately exercises the refusal for missing units. The output includes translation certificates, the held request, P01 inputs, two prediction profiles and three population fits.

`predictions.json` contains the values from the PharmPy objects in the order 0.5, 1, 2, 4, 8 and 12 hours at a 100 mg oral dose and a log clearance deviation of 0.2. The script requires absolute agreement to $10^{-9}$ mg/L for both profiles. The offline check recomputes the one-compartment curve analytically. Run the complete script to check the adapter and MANTRA together.

## Evidence

- `adapters/pharmpy/src/mantra_pharmpy` contains the model translations and prediction evaluator. The adapter README describes the boundary with the high-level PharmPy tools. Use the executable help for MANTRA option names.
- `adapters/pharmpy/tests/test_pharmpy_modeling_transforms.py` covers fixed parameters, unit declarations, structural edits and refusals. The CLI reads the separate hold through `mantra fit --held-request`.
- `validation/commutability` and `validation/scripts/verify_pharmpy_commutability.py` distinguish a model round trip from a comparison of predicted concentrations. `validation/iov_pharmpy/README.md` describes the binding of occasions and the limits of a column-based representation.
- `schemas/simulation-draws.schema.json` defines the supplied deviation. The absence of residual noise is explicit. The full population fits use the unmodified oral events.
