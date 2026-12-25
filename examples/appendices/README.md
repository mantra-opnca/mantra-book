# Evidence for the appendices

Run `python3 examples/appendices/check.py` from the book root. The script uses a temporary directory. With `--arithmetic` it uses Python and the saved inputs alone.

The command, artifact and troubleshooting exercises repeat the fit, simulation and record binding using the oral and record examples. The short fit and duplicate order are intentional. One yields estimates without convergence. The other yields a diagnostic report without events. The checks compare the reported scientific status with the result of the operation. The separate record exercise reconciles the individual source rows.

The worked case uses the stored training fit and the six test profiles in the longitudinal example. The migration, notation and sensitivity calculations use the density transformation, the lognormal moments and the analytical one-compartment concentration equation. These calculations do not test another modeling system.

The interchange exercise follows the SBML exchange validation approach of comparing each requested endpoint with a specified time course. The loss reaction gives a closed form for both concentration and amount. Six observed zeros in the event file are simulation placeholders. Never fit these zeros as experimental data. The test checks a single reaction and two outputs. It establishes neither general interchangeability nor the accuracy of sensitivities.
