# Visual evidence in the book

The survey covers the preface, six part openings, 32 chapters and thirteen appendices. It asks what a reader would have difficulty finding in an equation, table or command listing alone. The first group below records the resulting additions. The second explains where the existing treatment already serves the purpose.

The most useful subjects were dependencies across visits or participants, competing interpretations of the same observation, differences small enough to be concealed by plotting scale, and changes in a denominator. No example depends on identifying a physical specimen, apparatus or clinical procedure by sight. A stock photograph of a laboratory or patient would add little and could suggest that the simulated studies document actual participants. The tube and dose symbols in Chapter 2 identify record types.

## New figures and evidence

The [illustration directory](../../examples/illustrations) contains the Python generators. Each row gives the question behind the figure and the evidence a reviewer can check. The analytical illustrations show the assumptions in the text. They do not establish performance in other studies.

| Location | What the reader should see | Evidence or calculation |
|---|---|---|
| 2. Study data | At a single clock time the order of the missing sample and dose matters. Exclusion preserves a value, censoring supplies a limit. | All nine rows of `records/corrected.csv` in the examples. |
| 5. Observation models | Moving the mean while keeping one reporting threshold changes the area under the density. | Additive normal law with SD 0.08 mg/L, analytic CDF check. |
| 6. Model language | Holding the absorption rate changes the fitted curve at both ends of the sampling interval. | [Oral builds](../../examples/language) and observed medians. |
| 8. Marginal likelihood | The joint density and the quadratic approximation nearly coincide. Plotting the signed discrepancy exposes the asymmetry. | P01 and the independent joint density in `estimation/integrate.py`. Numerical minimization and a centered second derivative. |
| 9. Optimization | A zero component of the gradient need not produce a zero component of the step. | Six-visit conditional expected information in `investigations/check.py`. Solve the two-coordinate system with and without the cross term. |
| 10. Staged estimation | A single participant effect contributes to two occasion measurements. | Two independent occasion effects in the additive, no-carryover example. |
| 13. Uncertainty | Moving to the edge of the ellipse and intersecting it at a fixed value give different errors. | Chapter example with diagonal curvature 100 and off-diagonal 90. Complete the square to get 19u² + 100(v + 0.9u)² = 1. |
| 14. Predictive checks | The same 200 studies supply the percentile ribbons and ridges. Equal sampled peaks can conceal different times above a threshold. The two rank histograms expose ties at scheduled visits. | [Profile checks](../../examples/inference/profile_checks.py) reproduce the MANTRA plot tables and independently calculate ranks, visit percentiles and interpolated durations. [Figures](../../examples/inference/predictive.py) read the saved values. |
| 15. Covariates | A marginal and an adjusted slope have opposite signs. | Standardized correlations 0.60, 0.10 and 0.50, also checked in `investigations/evidence.py`. |
| 16. Model selection | Two large opposing individual changes account for much of the variation in the predictive comparison. | Read the rounded, paired changes from the chapter. Compare the six unrounded differences with `comparisons/check_alternatives.py`. |
| 18. Monte Carlo methods | Keeping the total weight fixed allows very different effective sample sizes. | Two four-draw examples. Divide the square of the sum by the sum of squares. |
| 20. Variational inference | A narrow approximation and a displaced one give different gaps. | Normal densities on the exact conditional SD scale and the analytic divergence in the chapter. |
| 21. High-dimensional models | A proxy coefficient and a weight coefficient can move in opposite directions while the sum barely changes. | Read the five fits from the table. The penalty comparison in `comparisons/check_alternatives.py` checks convergence, coefficients and likelihood. |
| 22. Joint models | A later observation revises a probability for an earlier visit. | Bayes updates and one transition in the two-state symptom example. |
| 22. Estimation and event histories | The same studies yield different variance estimates when the concentration records are excluded. Rounding to visits changes two hazard parameters together. Different recurrence clocks predict different trajectories for the same observed curve. Weekly counts give different filtered and smoothed probabilities. | [Paired recovery results and reproducible MANTRA analyses](../../examples/joint/README.md). |
| 23. Aggregate data | One likelihood can use two ways of reporting a study. Swapping a pair of responses preserves the mean and changes the association. | Count individual and aggregate contributions in `aggregate/events.json`. Use `aggregate/contrast.py` for the two pairings. |
| 27. Causal inference | Setting exposure removes the influence of the second biomarker on exposure while preserving the pathway to the event. | The dosing interruption example and the static intervention in the MANTRA causal exposure-response study. Only the selected pathways are shown. |
| 28. Bioequivalence | A single failure stays in the smaller denominator. | One symbol per study for the ratio 0.90 in the high-variability, rich 24-participant SIR calculation. Counts from `investigations/evidence.py` are checked against the validation report. |
| 29. Projects | Only one of two equally rounded estimates supplies the table. | Decision and candidate attempts reproduced by `workflow/check.py` and `comparisons/restore.py`. The separate repeat on four threads is outside the comparison. |
| 30. Execution | The job may exist even if the receipt never arrives. | A possible sequence under the MANTRA job contract. This is a schematic, not a remote execution log. |
| D. Worked cases | A smaller overall prediction error can coexist with a larger individual error. | Recalculate all twelve errors from `longitudinal/study.py` using the frozen training fit and Gaussian distribution. |

## Existing treatments retained

| Location | Editorial judgment |
|---|---|
| Preface and part openings | The frontispiece establishes the visual theme. Part epigraphs give readers space between technical sections. Keep evidence beside the claim it supports. |
| 1, 3, 4, 7 | The oral curve, mass balance, individual profile and predictive density already separate measured values, amounts and predictions. A second concentration curve without a changed assumption would duplicate the first. |
| 11, 12 | The boundary slice and sensitivity curves already show the relevant shapes. The new paired forecast comparison in Appendix D addresses a distinct prediction problem. |
| 17, 19 | A chain trace and distribution functions show sampling behavior and the discrete support directly. |
| 24–26 | Occupancy over time, alternative schedules and the area within an interval already illustrate the contrasts readers must make. |
| 31 and M | Build a figure from a CSV file in the document editor, compare renderings of one specification and trace 50 examples to the [gallery checks](../../examples/plots). |
| 32 | The native MANTRA predictive check preserves the link between the rendered plot and the report exercise. |
| A, B | The command and artifact atlases are searchable lookups. A static map would duplicate generated navigation and obscure exact names. |
| C | The troubleshooting table keeps the diagnostic, check and recovery side by side. Multiple conditions can hold at once, making a single decision tree misleading. |
| E, H | Migration and interchange depend on precise declarations and the scope of a certificate. A generic conversion diagram could imply unsupported equivalence. |
| F, G | Keep symbols, definitions, formulas and references searchable as text. Chapters 9 and 13 provide geometric readings of the curvature calculations. |
