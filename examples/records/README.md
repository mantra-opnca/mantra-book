# Study records

The simulated profile for P01 was rounded to ng/mL. The predose sample, exclusion, limit, weight, renal measurements and transcription error are synthetic teaching examples. Do not substitute this modified table for the oral study in Chapter 1.

Run `python3 examples/records/check.py` with MANTRA on PATH. The binding report accounts for nine source rows and twelve records. Only the dose differs between the two successful conversions. The invalid input produces a failed report without an event document.

The executable CSV data binding contract specifies unit conversions, explicit order, baseline covariates and series changes. The event validation studies check simultaneous records. The ADPPK binding study compares imported and explicitly constructed events. The example here uses a plain CSV binding and makes no ADaM conformance claim. The fitted covariate trajectories documentation distinguishes interpolation from joint estimation.

To write the binding from scratch, start in a new directory containing a copy of `corrected.csv` and run `sh /path/to/examples/records/build-binding.sh`. The script uses a POSIX shell and MANTRA, saves the individual responses in `edits.log` and writes the draft, exported binding, event records and report to the working directory. The chapter lists the commands without the log redirections.

The record check compares the chapter with the script, runs the script in a temporary directory, compares the exported profile and entire event document with the reference route, and tests refusal on `tied.csv`. The offline check compares the chapter and script without running MANTRA.

## One sample, two assays

The five rows in `visit.csv` are synthetic. From the book root, run `mkdir visit && cd visit && sh ../examples/records/visit.sh` to adapt the oral binding, export the profile and validate the event history. The files in the working directory include the profile, event document and report. This is a binding exercise. No model is fitted to these data.

The dose tags follow the categorical mapping in MANTRA's `fixtures/one_compartment_oral_iov.binding.json`. For route and endpoint codes, record values and series changes see `docs/data-binding.md` and `crates/mantra-data/src/lib.rs`. The numeric interpolation calculation follows `crates/mantra-engine/src/covariates.rs` and the declared imputation examples in `validation/covariates_time_varying`. The checks compare the two series points in the oral binding with a second event history containing an explicit repeat measurement at 4 hours.
