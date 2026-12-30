# Reduction and Model Master File exercises

From the book root with Python 3 and `mantra` on PATH, choose unused destinations.

~~~sh
python3 examples/evidence/run.py reduction effect-study
python3 examples/evidence/run.py mmf exposure-study
python3 examples/evidence/check.py --source ../mantra
python3 examples/evidence/figures.py
~~~

Each exercise copies only the inputs into a new folder. The rejection warning for 400 nmol is expected. The MMF exercise produces synthetic study files and a restricted packet. Keep the folder private if you substitute other data. The plan lists the MANTRA validation driver for the closed-form calculation. The book evaluates that formula in `run.py` and writes the same evidence fields. No commands are executed from the plan.

## Source and checks

The synthetic fixtures are from MANTRA, distributed under the [license](../../reference/model-library/LICENSE.txt) and [notice](../../reference/model-library/NOTICE.txt). Paths below are relative to a MANTRA source checkout.

* `validation/model_reduction/fixtures/pkpd*` supply the two models, protocol and requests. `template.json` transcribes `PKPD_LIMIT` in `validation/scripts/model_reduction.py`. Each declaration binds to the SHA-256 of the actual trace. The check evaluates both analytical solutions independently at the protected times.
* `validation/mmf/fixtures/*.json` supply the oral exercise. `validation/scripts/mmf_example.py` describes the design and `validation/mmf/reports/mmf_example.json` records the separate reassessments. The verification test includes an incorrect digest as a negative control.
* `validation/nlme_model_reduction/fixtures/protocol.json` and `reports/nlme_model_reduction.json` in that study give the research settings and full results. From a disposable MANTRA checkout, `just on-demand nlme-model-reduction` runs the Rust example and the independent Python comparison. The book reads the report without running the study or writing to MANTRA. The tail calculation integrates conditional probabilities over the normal effect on a grid of 0.01 standard deviations from −8 to 8. The source study integrates the density of the mean on a response grid. Tail areas must agree within 1% relative error.

`check.py --offline` checks the saved results and figures without MANTRA. Add `--source PATH` to compare fixtures, declarations and study findings. Without `--offline` both CLI exercises run in temporary folders. After reviewing a changed result, run `check.py --source PATH --record`, inspect `results.json`, then run `figures.py --write` and the checks again. Each of these scripts lives under `examples/evidence/`. Run the checks with normal Python assertions enabled.
