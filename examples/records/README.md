# Study records

The simulated profile for P01 was rounded to ng/mL. The predose sample, exclusion, limit, weight, renal measurements and transcription error are synthetic teaching examples. Do not substitute this modified table for the oral study in Chapter 1.

Run `python3 examples/records/check.py` with MANTRA on PATH. The binding report accounts for nine source rows and twelve records. Only the dose differs between the two successful conversions. The invalid input produces a failed report without an event document.

The executable CSV data binding contract specifies unit conversions, explicit order, baseline covariates and series changes. The event validation studies check simultaneous records. The ADPPK binding study compares imported and explicitly constructed events. The example here uses a plain CSV binding and makes no ADaM conformance claim. The fitted covariate trajectories documentation distinguishes interpolation from joint estimation.
