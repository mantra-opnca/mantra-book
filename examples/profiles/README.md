# Predictions, variability and exposure

Run `python3 examples/profiles/check.py --arithmetic` without MANTRA or omit the flag to repeat the software checks. The inputs are the package values from the [oral example](../oral/), not fitted values. The recorded calculations use the executable identified in that example.

| Chapter | MANTRA basis | Scope of this example |
| --- | --- | --- |
| 3 | Model authoring and map contracts, model map renderer and analytical validation studies | Inspect the structural and dependency maps. Check the analytical solution for every scheduled sample at 4 and 8 L/h. The extra compartment and saturable elimination are mathematical extensions. |
| 4 | Model package and parameter domains, covariance replication, occasion, grouping and population mixture studies | Require compilation when editing clearance. Verify the failed negative edit, the weight calculation and a two-effect factor by arithmetic. Neither the weight effect nor the second random effect is fitted here. |
| 5 | Likelihood library, likelihood fixtures and multiple-endpoint contribution study | Evaluate the two additive SDs at fixed population parameters. The censoring probabilities are independent normal calculations. |
| 6 | Stochastic simulation validation, output trace contract, virtual population events, derived metric and derived event studies | Check two replicates with and without noise. Compare records at one and two threads. Check continuous area and maximum against integration and differentiation of the oral equation. Calculate the sampled area by trapezoids. |

For continuous metrics, the independent area is the integral of the difference of the two exponentials. For sampled metrics the only calculation between scheduled values is linear interpolation. Absolute numerical comparisons use 0.00001 unless a value printed with fewer digits is being checked. The reproducibility comparison on simulated records uses exact equality.
