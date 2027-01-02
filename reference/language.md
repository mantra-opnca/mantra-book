# Every readable row of a `.mantra` document

This page is generated from the reader's own table; do not edit it. `docs/model-text.md` explains the
language and is the page to read first. To write this one again:

```sh
mantra dsl reference > docs/model-text-reference.md
```

Capitals stand for what you write: `NAME` or `A, B` for names, `N` for a number, `EXPRESSION` for any
expression, `LOGIT` for a number, a residual parameter or an expression, `[UNIT]` for a unit in its
brackets. Words between slashes are alternatives. `ANCHOR`, `ACTION`, `LAW` and `SCALE LAW` are
phrases with their own lists at the end, and `VALUE` is a value written as `mantra model` writes it, `tag(field = value)`.
A word listed here is one the grammar has; the compiler may still refuse it, and says why.

A section also takes every field of its grammar definition by the field's name in words. Those are not
repeated here: `mantra model explain` describes them.

## Sections

### Any random-effect block

```text
Same as A, B = A, B
```

### `Variability NAME`

```text
Level = subject
Level = occasion
Level = period
Level = inferred occasion
Level = group NAME within NAME
Level = group NAME
Max breakpoints = N
Count probabilities = fixed at N, N
Count probabilities = estimated from N, N
Locations = VALUE
Inadmissible count = VALUE
Starts at = every N doses
Starts at = each dose that changes tag NAME
Starts at = each dose that changes administration
Starts at = each dose
Starts at = each record of NAME
Starts at = each change of NAME
Before first = reject / own occasion / join first
Sharing = independent
Sharing = by dose tag NAME
Sharing = by value of NAME
Sharing = by administration
Missing value = reject / as level
```

### `Lumped occasion variability NAME`

```text
Parameter = NAME
Occasion effects = A, B
Max occasions = N
Starts at = every N doses
Starts at = each dose that changes tag NAME
Starts at = each dose that changes administration
Starts at = each dose
Starts at = each record of NAME
Starts at = each change of NAME
Before first = reject / own occasion / join first
Sharing = independent
Sharing = by dose tag NAME
Sharing = by value of NAME
Sharing = by administration
Missing value = reject / as level
```

### `Network NAME`

```text
Input NAME = center N, scale N [UNIT]
Layer = dense N identity / tanh / softplus / expit / relu, weights NAME, biases NAME, skip from N
Layer = dense N identity / tanh / softplus / expit / relu, weights NAME, biases NAME
Layer = dense N identity / tanh / softplus / expit / relu, weights NAME, skip from N
Layer = dense N identity / tanh / softplus / expit / relu, weights NAME
Output NAME = identity / positive, offset N, scale N [UNIT]
Output NAME = identity / positive, scale N [UNIT]
Initialization = glorot uniform / glorot normal, seed N, output gain N, digest "TEXT"
Initialization = glorot uniform / glorot normal, seed N, digest "TEXT"
```

### `Hidden Markov chain NAME`

```text
States = A, B

Initial logits
    NAME = reference or LOGIT

Transition logits from NAME
    NAME = reference or LOGIT

Transition rates from NAME
    NAME = N or NAME

Correlation A, B
    NAME = N or NAME
```

### `Processed value NAME`

```text
Source = EXPRESSION [UNIT]
Source label = NAME
Estimand = continuous prediction / sampled prediction / observed outcome
Metric = duration above N, strict / non strict
Metric = duration below N, strict / non strict
Metric = time of maximum, first / last
Metric = time of minimum, first / last
Metric = value at time N
Metric = first crossing of N, rising / falling / either
Window = before / after N to before / after N from first / last / next ANCHOR
Window = before / after N to before / after N from ANCHOR index N
Window = before / after N to before / after N
Window = before / after cycle N of NAME begins to before / after it ends
Window = before / after first / last / next ANCHOR to before / after the next
Window = before / after ANCHOR index N to before / after the next
Available = after window, refused before
Available = after window, N before
Available = reference regimen

Regimen
    Dose = first / last / next ANCHOR at N
    Dose = IV / extravascular N at N
    Dose = VALUE
    Period = N
    Burn in = N cycles
    Burn in = until periodic
    Maximum cycles = N
    Consecutive cycles = N
    Absolute tolerance = N
    Relative tolerance = N
```

### `Model event NAME`

```text
When = state start
When = event N of NAME
When = EXPRESSION rises above VALUE, hysteresis N
When = EXPRESSION rises above VALUE
When = EXPRESSION falls below VALUE, hysteresis N
When = EXPRESSION falls below VALUE
When = first / each ANCHOR
When = ANCHOR index N
If = A > B
Then = ACTION after N or NAME [UNIT], N times every N or NAME, state read at trigger / before application
Then = ACTION after N or NAME [UNIT], N times every N or NAME
Then = ACTION after N or NAME [UNIT], state read at trigger / before application
Then = ACTION after N or NAME [UNIT]
```

### `Spatial field NAME`

```text
Domain = planar / cylindrical / spherical, moving length EXPRESSION [UNIT]
Domain = planar / cylindrical / spherical, length N [UNIT]
Coordinate = NAME
Mesh = N uniform cells
Mesh = faces at N, N
Initial = polynomial N, N
Initial = N
Left boundary = zero flux
Left boundary = fixed at EXPRESSION
Left boundary = exchange with EXPRESSION at EXPRESSION
Right boundary = zero flux
Right boundary = fixed at EXPRESSION
Right boundary = exchange with EXPRESSION at EXPRESSION
Sensor output = NAME
Sensor selector = NAME
Sensor NAME = code N at record value NAME
Sensor NAME = code N at N
Sensor NAME = code N over N to N
```

### `Population mixture NAME`

```text
Weights = estimated
Weights = fixed
Class NAME = N
Class NAME covariance of NAME = [[N]]
Class NAME Cholesky factor of NAME = [[N]]
```

### `Gauss-Hermite cohort NAME`

```text
Parameter = NAME with spread NAME, N nodes
```

### `Dose values`

```text
Lag spread = N [UNIT]
```

### `FREM`

```text
Covariate NAME = log, reference N [UNIT], effect NAME, mean NAME
Covariate NAME = identity, reference N [UNIT], effect NAME, mean NAME
Categorical NAME = levels A, B, reference NAME
Categorical NAME shifts at NAME = NAME = PARAMETER
Categorical NAME model = general location
Categorical NAME model = threshold on NAME, cut at A, B
Cell COVARIATE LEVEL = NAME
Interaction A, B at COVARIATE LEVEL = NAME = PARAMETER
Trajectory NAME = state NAME, measured by NAME on identity / log scale
Trajectory NAME = curve NAME, measured by NAME on identity / log scale
Trajectory NAME domain = real / positive
Trajectory NAME effects = none
Trajectory NAME effects = A, B
Trajectory NAME associated effects = A, B
Trajectory NAME associated effects = none
Trajectory NAME structural pathway = yes
Trajectory NAME structural pathway = no
Trajectory NAME structural parameters = A, B
Trajectory NAME time origin = state start
Trajectory NAME time origin = N
Trajectory NAME window = N to N
```

### `Unit definitions`

```text
Substance NAME molar mass = N [UNIT]
Substance NAME molar mass = N [UNIT], reference
Substance NAME source = "TEXT"
Equivalence = 1 NAME is N NAME by mass / amount, source "TEXT"
Equivalence = 1 NAME is N NAME by mass / amount
```

## Components

### `Differential equations NAME`

```text
Dose = into NAME through transit, rate NAME, stages VALUE, bioavailability NAME
Dose = into NAME through transit, rate NAME, stages VALUE
IV dose = into NAME
Extravascular dose = into NAME through transit, rate NAME, stages VALUE, bioavailability NAME
Extravascular dose = into NAME through transit, rate NAME, stages VALUE
Extravascular dose = into NAME
Algebraic NAME constraint = EXPRESSION
Algebraic NAME guess = N
Algebraic NAME unit = [UNIT]
History NAME = N or NAME
History NAME = VALUE
Assignment NAME NAME = N or NAME
Reaction NAME = A + B -> C
Reaction NAME forward = EXPRESSION
Reaction NAME reverse = EXPRESSION
Reaction NAME rate = EXPRESSION
Reaction NAME volume = EXPRESSION
Reaction NAME basis = amount
Noise drivers = A, B
Noise interpretation = ito / stratonovich
Diffusion NAME by NAME = EXPRESSION
IV dose amount = N or NAME
IV dose bioavailability = N or NAME
IV dose duration = N or NAME
IV dose lag = N or NAME
IV dose rate = N or NAME
IV dose lag spread = N [UNIT]
IV dose shape = bolus or infusion
IV dose shape = bolus
IV dose shape = infusion
Extravascular dose amount = N or NAME
Extravascular dose bioavailability = N or NAME
Extravascular dose duration = N or NAME
Extravascular dose lag = N or NAME
Extravascular dose rate = N or NAME
Extravascular dose lag spread = N [UNIT]
Extravascular dose shape = bolus or infusion
Extravascular dose shape = bolus
Extravascular dose shape = infusion
```

### `Type = mammillary linear`

```text
Dosing = depots and absorption model
Dosing = depots
Dosing = absorption by VALUE
Dosing = IV bolus / infusion / extravascular first order
IV dose = into central
Extravascular dose = depots and absorption model
Extravascular dose = depots
Extravascular dose = absorption by VALUE
Depot = rate NAME, bolus / zero order / both doses, share NAME, released over N or NAME after N or NAME
Depot = rate NAME, bolus / zero order / both doses, share NAME, released over N or NAME
Depot = rate NAME, bolus / zero order / both doses, share NAME
Depot = rate NAME, bolus / zero order / both doses, released over N or NAME after N or NAME
Depot = rate NAME, bolus / zero order / both doses, released over N or NAME
Depot = rate NAME, bolus / zero order / both doses
Absorption share = NAME
Absorption model = VALUE
Extravascular depot = rate NAME, bolus / zero order / both doses, share NAME, released over N or NAME after N or NAME
Extravascular depot = rate NAME, bolus / zero order / both doses, share NAME, released over N or NAME
Extravascular depot = rate NAME, bolus / zero order / both doses, share NAME
Extravascular depot = rate NAME, bolus / zero order / both doses, released over N or NAME after N or NAME
Extravascular depot = rate NAME, bolus / zero order / both doses, released over N or NAME
Extravascular depot = rate NAME, bolus / zero order / both doses
Extravascular absorption share = NAME
Extravascular absorption model = VALUE
IV dose amount = N or NAME
IV dose bioavailability = N or NAME
IV dose duration = N or NAME
IV dose lag = N or NAME
IV dose rate = N or NAME
IV dose lag spread = N [UNIT]
Extravascular dose amount = N or NAME
Extravascular dose bioavailability = N or NAME
Extravascular dose duration = N or NAME
Extravascular dose lag = N or NAME
Extravascular dose rate = N or NAME
Extravascular dose lag spread = N [UNIT]
Peripheral = clearance NAME, volume NAME
Peripheral = none
```

### `Type = matrix exponential`

```text
Transfer = NAME -> NAME at NAME
Elimination = NAME at NAME
IV dose = into NAME
Extravascular dose = into NAME
IV dose amount = N or NAME
IV dose bioavailability = N or NAME
IV dose duration = N or NAME
IV dose lag = N or NAME
IV dose rate = N or NAME
IV dose lag spread = N [UNIT]
IV dose shape = bolus or infusion
IV dose shape = bolus
IV dose shape = infusion
Extravascular dose amount = N or NAME
Extravascular dose bioavailability = N or NAME
Extravascular dose duration = N or NAME
Extravascular dose lag = N or NAME
Extravascular dose rate = N or NAME
Extravascular dose lag spread = N [UNIT]
Extravascular dose shape = bolus or infusion
Extravascular dose shape = bolus
Extravascular dose shape = infusion
```

### `Type = one compartment linear`

```text
IV dose = into central
Extravascular dose = absorbed at NAME
IV dose amount = N or NAME
IV dose bioavailability = N or NAME
IV dose duration = N or NAME
IV dose lag = N or NAME
IV dose rate = N or NAME
IV dose lag spread = N [UNIT]
Extravascular dose amount = N or NAME
Extravascular dose bioavailability = N or NAME
Extravascular dose duration = N or NAME
Extravascular dose lag = N or NAME
Extravascular dose rate = N or NAME
Extravascular dose lag spread = N [UNIT]
```

### `Type = transit absorption linear`

```text
IV dose = into central
Extravascular dose = through transit
IV dose amount = N or NAME
IV dose bioavailability = N or NAME
IV dose duration = N or NAME
IV dose lag = N or NAME
IV dose rate = N or NAME
IV dose lag spread = N [UNIT]
Extravascular dose amount = N or NAME
Extravascular dose bioavailability = N or NAME
Extravascular dose duration = N or NAME
Extravascular dose lag = N or NAME
Extravascular dose rate = N or NAME
Extravascular dose lag spread = N [UNIT]
Peripheral = clearance NAME, volume NAME
Peripheral = none
```

## Likelihoods

### `Likelihood = aggregate likelihood`

```text
Term NAME = VALUE
Term NAME observes = value
Term NAME observes = summary NAME
Term NAME when = EXPRESSION
```

### `Likelihood = hidden markov likelihood`

```text
Initial logits
    NAME = reference or LOGIT

Transition logits from NAME
    NAME = reference or LOGIT

Transition rates from NAME
    NAME = N or NAME

Emissions
    NAME = LAW
```

### `Likelihood = hidden markov member`

```text
Emissions
    NAME = LAW
```

### `Likelihood = mbma order statistic summary`

```text
Quantile = N from NAME
Quantile = N
```

### `Likelihood = mbma truncated summary`

```text
Censoring = NAME below NAME
```

### `Likelihood = mixed likelihood`

```text
Component = point mass at N, logit weight NAME
Component = point mass at N, reference
Component = FAMILY(PARAMETER = prediction) excluding N, N, logit weight NAME
Component = FAMILY(PARAMETER = prediction) excluding N, N, reference
Component = FAMILY(PARAMETER = prediction), logit weight NAME
Component = FAMILY(PARAMETER = prediction), reference
```

### `Likelihood = observed lag likelihood`

```text
Initial = VALUE
After N = VALUE
Otherwise = VALUE
```

### `Likelihood = sample size scaled`

```text
N = summary NAME
```

### `Likelihood = time to event`

```text
Process = recurrent on total / gap clock from NAME
Process = recurrent on total / gap clock
Risk gaps = suspended at NAME, resumed at NAME
Cause recorded as = NAME
Cause NAME = code N, hazard NAME
```

## Compositions

A document begins with `Composition NAME` in place of `Model NAME` where its model is put together from
other files. `CHILD.PORT` is an output or an input one of them declares, and `exposure.NAME` is an
`Exposure` of the document.

### `Composition NAME`

```text
Version = v1alpha1
Version = v1alpha2
Model NAME = "TEXT"
Hash NAME = "TEXT"
Dose into NAME
Shared parameter NAME = CHILD.PARAMETER, CHILD.PARAMETER at N
Joint variability = A, B
Connect CHILD.PORT -> CHILD.PORT times N [UNIT]
Connect CHILD.PORT -> CHILD.PORT converting [UNIT] to [UNIT]
Connect CHILD.PORT -> CHILD.PORT
```

### `Exposure NAME`

```text
Source = CHILD.PORT
Estimand = continuous prediction / sampled prediction / observed outcome
Metric = cumulative integral
Metric = duration above N, strict / non strict
Metric = duration below N, strict / non strict
Metric = time of maximum, first / last
Metric = time of minimum, first / last
Metric = value at time N
Metric = first crossing of N, rising / falling / either
Window = before / after N to before / after N from first / last / next ANCHOR
Window = before / after N to before / after N from ANCHOR index N
Window = before / after N to before / after N
Window = before / after cycle N of NAME begins to before / after it ends
Window = before / after first / last / next ANCHOR to before / after the next
Window = before / after ANCHOR index N to before / after the next
Available = after window, refused before
Available = after window, N before
Available = reference regimen
Metric = VALUE
Window = VALUE
Available = VALUE
Unit = UNIT

Regimen
    Dose = first / last / next ANCHOR at N
    Dose = IV / extravascular N at N
    Dose = VALUE
    Period = N
    Burn in = N cycles
    Burn in = until periodic
    Maximum cycles = N
    Consecutive cycles = N
    Absolute tolerance = N
    Relative tolerance = N
```

## Beside the model

These sections are in no package. A request without a name goes with every build; one with a name, and
every recipe, goes with the builds that select it. `Default build = NAME` and `Default settings = NAME`
stand above the first heading.

### `Held parameters [NAME]`

```text
Parameter = A, B
Variance = A, B
Effects = A, B
Block = NAME
Covariance = A, B
Correlation = A, B
```

### `Population prior [NAME]`

```text
Parameter = NAME
Parameters = A, B
Effects = A, B
Block = NAME
Measure = natural
Measure = chart
Chart = NAME
Charts = A, B
Distribution = normal
Distribution = lognormal
Distribution = student t
Distribution = beta
Distribution = inverse gamma
Distribution = multivariate normal
Distribution = inverse Wishart
Distribution = flat
Distribution = Dirichlet
Distribution = ordered normal
Distribution = latent loadings
Distribution = network roughness
Distribution = regularized horseshoe
Distribution = Bayesian group LASSO
Concentration = NAME N, NAME N
Network = NAME
Output = NAME
Line = NAME from N to N, N points, at NAME N, NAME N
Line = NAME from N to N, N points
Tau = N
Weight SD = N
Group NAME weight = N
Group NAME = A, B
Units = NAME N, NAME N
Global = SCALE LAW
Local = SCALE LAW
Slab = Student t, degrees of freedom N, scale N
Slab = fixed N
Rate squared = gamma, shape N, rate N
Rate = fixed N
Rate = SCALE LAW
Mean = N, N
SD = N
SD = N, N
Variance = N
Precision = N
Precision = [[N]]
Historical SE = N
Lower = N
Upper = N
Probability = N
Mu = N
Sigma = N
Median = N
GSD = N
Degrees of freedom = N
Location = N
Scale = N
Alpha = N
Beta = N
Covariance = [[N]]
Precision multiplier = N
Mode = [[N]]
Omega prior = [[N]]
Support = truncate to parameter domain
Description = "TEXT"
Provenance = JSON
Policy = JSON
```

### `Data [NAME]`

```text
Events = "TEXT"
```

### `Fit settings [NAME]`

The section without a name holds for every fit; one named set may stand over it. `default` is the
common section alone. An empty place in the third column means that what holds depends on the
optimizer or the model, or that nothing does.

| Row | Value | Without it | Flag of `mantra fit` |
| --- | --- | --- | --- |
| `Optimizer` | natural-gradient / fisher / euclidean / bfgs / lbfgs / rbfgs / rtr / riemannian-trust-region / joint-simultaneous / gage / cma-es / multistart / full-fisher-rao-trust-region / iterative-two-stage / saem / importance-sampling / importance-em / variational / nuts / metropolis-gibbs / npag / group-lasso / ess | `rtr` | `--optimizer` |
| `Max iterations` | a whole number, 0 or more | `30` | `--max-iterations` |
| `Population objective` | marginal-integral / first-order-gaussian-continuous / first-order-conditional-gaussian-continuous / prior-moment-gaussian-continuous / iterative-two-stage-gaussian / stochastic-approximation-em / importance-sampling-continuous / importance-sampling-em / gaussian-variational-bound / bayesian-joint-continuous / discrete-mixing-continuous | `marginal-integral` | `--population-objective` |
| `First order information` | full / block-diagonal |  | `--first-order-information` |
| `Prior moment nodes` | 3 / 5 |  | `--prior-moment-nodes` |
| `Quadrature nodes` | a whole number, 1 or more |  | `--agq-nodes` |
| `Quadrature grid factor` | lower-cholesky-of-inverse / inverse-transpose-cholesky |  | `--agq-grid-factor` |
| `Quadrature anchor` | conditional-hessian / prior-floored |  | `--agq-anchor` |
| `Expected curvature` | yes / no | `no` | `--expected-curvature` |
| `Entry law` | entrant_population / origin_population |  | `--entry-law` |
| `Fixed effect metric` | auto / eta-zero / conditional-gauss-newton | `auto` | `--fixed-effect-metric` |
| `Latent coordinates` | centered / non-centered | `centered` | `--latent-coordinates` |
| `Inner treatment` | cold-start / warm-start / warm-start-with-predictor / inexact-inner |  | `--inner-treatment` |
| `Inexact inner max iterations` | a whole number, 0 or more |  | `--inexact-inner-max-iterations` |
| `Occasion metric` | block-diagonal / dense |  | `--occasion-metric` |
| `Occasion log determinant` | linearized-finite-difference / exact |  | `--occasion-logdet` |
| `Log determinant step` | a number above 0 |  | `--logdet-finite-difference-step` |
| `Trust region step` | riemannian / conventional | `riemannian` | `--trust-region-step` |
| `Block schedule` | two whole numbers, `A, B` |  | `--block-schedule` |
| `Plateau objective` | historical / absolute / relative | `historical` | `--plateau-objective` |
| `Plateau step gate` | historical / none / a positive number | `historical` | `--plateau-step-gate` |
| `Acceptance ratio` | a number above 0 |  | `--acceptance-ratio` |
| `Smallest radius` | a number above 0 |  | `--radius-min` |
| `Largest radius` | a number above 0 |  | `--radius-max` |
| `Armijo c1` | a number above 0 |  | `--armijo-c1` |
| `Armijo backtrack` | a number above 0 |  | `--armijo-backtrack` |
| `Armijo max trials` | a whole number, 1 or more |  | `--armijo-max-trials` |
| `Conditional Hessian stop below` | a number |  | `--conditional-hessian-stop-below` |
| `Conditional Hessian flag below` | a number |  | `--conditional-hessian-flag-below` |
| `Covariance pivot floor` | a number above 0 |  | `--covariance-pivot-floor` |
| `Allow fewer subjects than Omega coordinates` | yes / no | `no` | `--allow-fewer-subjects-than-omega-coordinates` |
| `Saddle policy` | off / audit / escape |  | `--saddle-policy` |
| `Saddle metric` | unit-reference / information |  | `--saddle-metric` |
| `Saddle scale NAME` | a positive number |  | `--saddle-scale` |
| `Saddle max resets` | a whole number, 0 or more |  | `--saddle-max-resets` |
| `Saddle gradient tolerance` | a number above 0 |  | `--saddle-gradient-tolerance` |
| `Saddle curvature tolerance` | a number above 0 |  | `--saddle-curvature-tolerance` |
| `Saddle radius` | a number above 0 |  | `--saddle-radius` |
| `Saddle smallest radius` | a number above 0 |  | `--saddle-min-radius` |
| `Saddle max trials` | a whole number, 0 or more |  | `--saddle-max-trials` |
| `Variational step check` | same-draws / next-draws |  | `--variational-step-check` |
| `Search request` | "PATH", from the document |  | `--search-request` |
| `Trust region bounds` | "PATH", from the document |  | `--trust-region-bounds` |
| `Group LASSO request` | "PATH", from the document |  | `--group-lasso-request` |
| `Fisher Rao request` | "PATH", from the document |  | `--fisher-rao-request` |
| `Iterative two stage request` | "PATH", from the document |  | `--its-request` |
| `SAEM request` | "PATH", from the document |  | `--saem-request` |
| `Importance sampling request` | "PATH", from the document |  | `--importance-request` |
| `Importance EM request` | "PATH", from the document |  | `--importance-em-request` |
| `Variational request` | "PATH", from the document |  | `--variational-request` |
| `Sampling request` | "PATH", from the document |  | `--sampling-request` |
| `Support request` | "PATH", from the document |  | `--support-request` |
| `Segmentation request` | "PATH", from the document |  | `--segmentation-request` |
| `Stage request` | "PATH", from the document |  | `--stage-request` |
| `Uncertainty` | none / default | `default` | `--no-uncertainty` |
| `Uncertainty request` | "PATH", from the document |  | `--uncertainty-request` |
| `Uncertainty draws` | a whole number, 1 or more |  | `--uncertainty-draws` |
| `Uncertainty objective changes` | yes / no | `no` | `--uncertainty-d-ofv` |
| `Output trace request` | "PATH", from the document |  | `--output-trace-request` |
| `Exclude zero variance records` | yes / no | `no` | `--exclude-zero-variance-records` |
| `ODE solver` | declared / per_fit | `declared` | `--ode-solver` |
| `ODE value solver` | bdf / auto / tsit45 / esdirk34 / rodas4 / rodas4_jet / tsit45_jet / vern7_jet | `bdf` | `--generic-ode-solver-value-only` |
| `ODE first order solver` | bdf / auto / tsit45 / esdirk34 / rodas4 / rodas4_jet / tsit45_jet / vern7_jet | `bdf` | `--generic-ode-solver-first-order` |
| `ODE second order solver` | bdf / auto / tsit45 / esdirk34 / rodas4 / rodas4_jet / tsit45_jet / vern7_jet | `auto` | `--generic-ode-solver-second-order` |
| `ODE higher order solver` | bdf / auto / tsit45 / esdirk34 / rodas4 / rodas4_jet / tsit45_jet / vern7_jet | `bdf` | `--generic-ode-solver-higher-order` |
| `ODE backend` | auto / integrator / affine_split | `auto` | `--generic-ode-backend` |
| `ODE linear solver` | dense / sparse / auto | `dense` | `--generic-ode-linear-solver` |
| `ODE relative tolerance` | a number above 0 and at most 0.01 | `1e-8` | `--generic-ode-rtol` |
| `ODE absolute tolerance` | a number above 0 | `1e-10` | `--generic-ode-atol` |
| `ODE derivative tolerance factor` | a number above 0 | `1e2` | `--generic-ode-deriv-atol-factor` |
| `ODE state tolerance NAME` | a positive number |  | `--generic-ode-state-atol` |
| `ODE step budget` | a whole number, 1 or more | `5000` | `--generic-ode-step-budget` |
| `ODE sensitivity error control` | included / excluded | `included` | `--generic-ode-sensitivity-error-control` |
| `ODE gradient` | forward / checkpointed_adjoint / contracted_adjoint | `forward` | `--ode-gradient` |
| `Guard margin` | a number above 0 and at most 0.01 | `1e-6` | `--guard-margin` |
| `Algebraic pivot floor` | a number above 0 and at most 1 | `1e-6` | `--algebraic-pivot-floor` |
| `Eta optimizer` | damped-newton / fisher-scoring / trust-region | `damped-newton` | `--eta-optimizer` |
| `Eta predictor` | off / accepted-step / accepted-step-and-line-search | `off` | `--eta-predictor` |
| `Unidentifiable eta policy` | ignore / shrink-to-prior-mean / strict-error | `ignore` | `--unidentifiable-eta-policy` |
| `Identifiability threshold` | a number above 0 | `0.01` | `--identifiability-threshold` |
| `Laplace gradient backend` | auto / full-implicit-closure / implicit-adjoint | `auto` | `--laplace-gradient-backend` |
| `Trust region curvature` | exact / adaptive | `exact` | `--rtr-curvature` |
| `Joint pass` | auto / direct / factored | `auto` | `--joint-pass` |
| `Numerical mode` | strict / relaxed | `strict` | `--numerical-mode` |
| `Process noise information` | sensitivity-filter / joint-covariance | `sensitivity-filter` | `--sde-information-route` |
| `Max quadrature points` | a whole number, 1 or more |  | `--max-quadrature-points` |
| `Capture failures` | yes / no | `no` | `--capture-failures` |
| `Retry captured subjects` | yes / no | `yes` | `--retry-captured-subjects` |
| `Threads` | a whole number, 1 or more |  | `--threads` |
| `Lanes` | a whole number, 1 or more |  | `--lanes` |
| `Device` | off / cuda | `off` | `--device` |

The other flags of `mantra fit` are no setting:

| Flag | Why |
| --- | --- |
| `--held-request` | the `Held parameters` section writes it |
| `--population-prior` | the `Population prior` section writes it |
| `--model-source` | the `Expand model` section reads it |
| `--build-record` | `mantra dsl fit` gives it |
| `--keep-source` | it is what one run keeps in its bundle |
| `--no-retry-captured-subjects` | `Retry captured subjects = no` says it |
| `--latent-seed` | it reads another run's result |
| `--resume` | it goes on from another run's checkpoint |
| `--checkpoint-every` | it is about one run's own files |
| `--search-project` | it is where one run keeps its records |
| `--output` | it is where one run writes |
| `--bundle` | it is where one run writes |
| `--overwrite` | leave to replace files is given on the command line alone |
| `--solver-telemetry` | it is where one run writes |
| `--progress` | it is how one run is shown |
| `--verbosity` | it is how one run is shown |
| `--quiet` | it is how one run is shown |
| `--verbose` | it is how one run is shown |
| `--progress-interval` | it is how one run is shown |
| `--progress-format` | it is how one run is shown |
| `--progress-destination` | it is how one run is shown |
| `--progress-file` | it is how one run is shown |
| `--color` | it is how one run is shown |
| `--status-snapshot` | it is how one run is shown |

### `Add lumped occasion variability NAME`

```text
Parameter = NAME
Block = NAME
Variance = N
Max occasions = N
Occasion effects = A, B
Starts at = every N doses
Starts at = each dose that changes tag NAME
Starts at = each dose that changes administration
Starts at = each dose
Starts at = each record of NAME
Starts at = each change of NAME
Before first = reject / own occasion / join first
Sharing = independent
Sharing = by dose tag NAME
Sharing = by value of NAME
Sharing = by administration
Missing value = reject / as level
```

### `Create network NAME`

```text
Input NAME = center N, scale N [UNIT]
Hidden = dense N identity / tanh / softplus / expit / relu
Output NAME = identity / positive, offset N, scale N [UNIT]
Output NAME = identity / positive, scale N [UNIT]
Bias = yes
Bias = no
Initialize = glorot uniform / glorot normal, seed N, output gain N
Initialize = glorot uniform / glorot normal, seed N
Replace NAME = EXPRESSION
```

### `Expand model NAME`

```text
Source = "TEXT"
Base = NAME

Call NAME as NAME
    Changes = A, B
    NAME = VALUE
```

### `Construct FREM NAME`

```text
Covariate NAME = log, reference N [UNIT], effect NAME, mean NAME
Covariate NAME = log, reference N, effect NAME, mean NAME
Covariate NAME = log, reference N [UNIT]
Covariate NAME = log, reference N
Covariate NAME = identity, reference N [UNIT], effect NAME, mean NAME
Covariate NAME = identity, reference N, effect NAME, mean NAME
Covariate NAME = identity, reference N [UNIT]
Covariate NAME = identity, reference N
Targets = A, B
Hold means = yes
Hold means = no
Hold response covariance = yes
Hold response covariance = no
Categorical NAME = general location, reference NAME
Categorical NAME = threshold, reference NAME
Categorical NAME shifts = A, B
Interaction = A, B
Minimum cell subjects = N
Events = "TEXT"
```

### `Build NAME`

```text
Model = NAME
Held parameters = NAME instead of base and generated
Held parameters = NAME and generated
Held parameters = NAME instead of base
Held parameters = none
Held parameters = NAME
Population prior = NAME instead of base
Population prior = none
Population prior = NAME
Data = NAME instead of base
Data = none
Data = NAME
Fit settings = NAME
Add lumped occasion variability = NAME
Create network = NAME
Expand model = NAME
Construct FREM = NAME
```

## Phrases inside a row

### `ANCHOR`, an instant

```text
IV dose record with tag NAME = NAME
IV dose record with tag NAME
IV dose record
extravascular dose record with tag NAME = NAME
extravascular dose record with tag NAME
extravascular dose record
dose record with tag NAME = NAME
dose record with tag NAME
dose record
IV dose administration with tag NAME = NAME
IV dose administration with tag NAME
IV dose administration
extravascular dose administration with tag NAME = NAME
extravascular dose administration with tag NAME
extravascular dose administration
dose administration with tag NAME = NAME
dose administration with tag NAME
dose administration
IV infusion start with tag NAME = NAME
IV infusion start with tag NAME
IV infusion start
extravascular infusion start with tag NAME = NAME
extravascular infusion start with tag NAME
extravascular infusion start
infusion start with tag NAME = NAME
infusion start with tag NAME
infusion start
IV infusion end with tag NAME = NAME
IV infusion end with tag NAME
IV infusion end
extravascular infusion end with tag NAME = NAME
extravascular infusion end with tag NAME
extravascular infusion end
infusion end with tag NAME = NAME
infusion end with tag NAME
infusion end
reset of every compartment
reset of A, B
marker NAME
state start
occasion start
period start
previous record
previous observation of NAME
previous observation
event of NAME
```

### `ACTION`, what a model event does

```text
IV / extravascular dose of VALUE with bioavailability VALUE
IV / extravascular dose of VALUE
set NAME to EXPRESSION
reset every compartment
reset A, B
breakpoint
```

### A likelihood in one phrase, `Likelihood = ...`

```text
FAMILY(PARAMETER = prediction)
```

### `LAW`, the law of a hidden state

```text
FAMILY(PARAMETER = prediction)
VALUE
```

### `SCALE LAW`, the law of a shrinkage prior's scale

```text
half Cauchy, scale N
half Student t, degrees of freedom N, scale N
half normal, scale N
exponential, rate N
lognormal, mu N, sigma N
inverse gamma, shape N, scale N
gamma, shape N, rate N
fixed N
```

## Diagnostic codes

A code is stable and its message is not. `unread_CLASS` is the one family not listed: a warning
that nothing reads a declaration of that class.

| Code | Meaning |
| --- | --- |
| `ambiguous_name` | An expression reads a bare name that two classes share. Say which: `fixed(CL)`, `individual(CL)`. |
| `child` | A model a composition names cannot be read, or has an error of its own. The message gives the first. |
| `compiler` | The compiler refuses the model. The message is its own. |
| `composition` | The models cannot be put together as the rows say. The message is that of what puts them together. |
| `covariance` | A covariance row is not between two effects, or `Other covariances` is not 0. |
| `covariance_not_stated` | A covariance that will be estimated has no starting value. |
| `covariate` | A row under `Covariates` is not `NAME imputation = RULE`. |
| `duplicate_declaration` | A name is declared twice in one class. Both places are given. |
| `duplicate_derivative` | A state has two equations. |
| `duplicate_field` | Two rows say the same thing. |
| `duplicate_model` | There are two `Model` headings. |
| `duplicate_section` | A section a model has once is given twice. |
| `draft` | The model alone does not compile, and a build of the document expands it before anything else. That build can be made; the model as written cannot. |
| `extension` | A module that adds to the language cannot be used or read, or what it wrote is not what it registered. The message names the module. |
| `factor` | A `factor` row has the wrong number of values for its place in the lower triangle. |
| `generated` | A build whose recipe holds what it adds has holds of its own and does not say that it has both, or says so and no recipe holds anything. |
| `grammar` | The rows can be read, but the declaration they make is not one the grammar takes. |
| `heading_name` | The name after a heading has a space and no quotes, or the heading takes no name. |
| `held` | Something to hold is not in the built model, or cannot be held as the row says. |
| `held_prior` | A build holds a parameter and puts a prior on it. The build, the hold and the prior are all given. |
| `incomplete_heading` | A heading lacks the name it needs, or `Observe` lacks the component it reads. |
| `inherited` | A build names a request where an unnamed one is inherited, and does not say `instead of base`. |
| `initial` | A starting value is neither a number nor an individual parameter. |
| `input` | An input is not `covariate(NAME) [unit]`. |
| `language_version` | The document states a version of the language this MANTRA does not read. |
| `metadata` | A value under `Package metadata` is not JSON, or gives a name twice. |
| `misplaced_section` | A section of a model stands in a composition, or one of a composition in a model. |
| `missing_derivative` | A state has no equation. |
| `missing_domain` | A parameter does not say which values it may take. |
| `missing_field` | A section lacks something it needs. The message names the row that gives it. |
| `missing_unit` | A value has no unit. A parameter without a dimension is `[1]`. |
| `missing_value` | A parameter has a unit and no starting value. |
| `name` | A name is not plain and not in quotes. |
| `no_component` | The model has no component or equations. |
| `no_endpoint` | The model observes nothing. |
| `no_heading` | A row stands above the first heading. |
| `no_model` | There is no `Model` heading. |
| `not_run` | Note: a build has a recipe, which a check does not run. |
| `not_a_number` | A number was expected. |
| `not_a_row` | A line is neither a heading nor a row, or is a row its section does not read. |
| `port` | A connection, an exposure or a shared parameter names what its child does not have. The message lists what it has. |
| `prior` | A prior cannot be used on the built model. The message is the prior's own check. |
| `recipe` | A recipe could not be carried out. The message is that of what runs it. |
| `reserved_name` | A section is named `base` or `none`, or a set of settings `default`, which a selection reads as something else. |
| `resolved_value` | Note: the package stores a value in another form than it was given, such as an SD as a variance. |
| `setting` | A fit setting has a value it does not take. The message says which it does. |
| `settings` | Two fit settings that hold cannot stand together, or one needs another. Both are named with where they came from. |
| `stale_child` | A child is not the model its `Hash` row pins. The message gives the hash it has now. |
| `structural_zero` | A covariance is given between two groups the structure keeps apart. |
| `structure` | A `Structure` is neither `dense` nor `blocks (A, B), (C)`. |
| `structure_not_stated` | A block of two or more effects does not say how they vary together. |
| `unclosed_bracket` | A bracket is open at the end of a row. |
| `table` | A table's first line names a column it does not have, or a line has more or fewer cells than that. |
| `undeclared_name` | Nothing declares the name. It is never taken for a covariate. |
| `unfinished_row` | A row ends with an operator, a comma or `=`. |
| `unknown_build` | `Default build` or `Model` names nothing in the document. |
| `unknown_domain` | The words after a parameter's unit are no domain. |
| `unknown_field` | The section has no such row. The message lists those it has. |
| `unknown_heading` | A line looks like a heading and is none. |
| `unknown_section` | A `Build` row names a section the document does not have. |
| `unknown_setting` | A row under `Fit settings` is no setting. The message says where it belongs instead, where it has a place. |
| `unknown_settings` | `Default settings`, a `Build` or the caller names a set of settings the document does not have. |
| `unknown_word` | A value is not one of the words the row takes. |
| `unreadable` | A value or an expression cannot be read. The message says where it stopped. |
| `unselected` | Warning: no build selects a named request or recipe. |
| `unsupported` | The document says something this version of the language has no form for. |
| `unverified_unit` | Note: the compiler could not check a unit, usually because a covariate declares none. |
| `wrong_class` | The name is declared, but as something the row cannot read. |

## Extensions that come with MANTRA

A document uses these without naming them. `docs/model-text-extensions.md` says how they work and how to
write another; `mantra dsl extensions --source ID` prints the module itself.

### `mantra.transit` 1.0.0

A chain of transit compartments between two states.

`Transit PREFIX from SOURCE to DESTINATION`, under `Differential equations`. Compartments PREFIX1, PREFIX2, ... in series from SOURCE to DESTINATION, each left at one rate. It writes the compartments and the whole equation of DESTINATION; what leaves SOURCE stays the author's.

| Part | Holds | Without it | Says |
| --- | --- | --- | --- |
| row `Compartments` | a whole number, 1 or more | needed | How many there are between the two states |
| row `Rate` | an expression | needed | The rate each is left at, in 1/time |
| row `Initial` | an expression | needed | The amount each begins with: a number or an individual parameter |
| row `Unit` | a unit | needed | The unit of their amount |

It writes `State`, `Initial`, `derivative`.

### `mantra.hmm` 1.0.0

Normal emissions of a shared hidden Markov chain.

`Gaussian emissions from CHAIN`, under `Observe`. The measurement is normal in each state of the hidden chain CHAIN, with the mean and the SD of its line. The chain itself is a `Hidden Markov chain` section.

| Part | Holds | Without it | Says |
| --- | --- | --- | --- |
| column `State` | a name | needed | A state of the chain |
| column `Mean` | an expression | `prediction` | Its mean, which may read `prediction` |
| column `SD` | an expression | needed | Its standard deviation |

It writes `Likelihood`, `Chain`, `Emissions`.

### `mantra.irt` 1.0.0

Items of a scale that read one latent trait.

`Three parameter logistic items from COMPONENT`, a section of its own. Items scored 0 or 1. An item's response is 1 with probability expit(A * (Disability - B)), or whatever the disability with a weight whose logit, relative to that response, is LC. For an item ITEM it writes the parameters A_ITEM, B_ITEM and LC_ITEM.

| Part | Holds | Without it | Says |
| --- | --- | --- | --- |
| row `Disability` | an expression | needed | The latent trait, which every item of the table reads |
| column `Item` | a name | needed | Its name, which its measurement takes |
| column `Discrimination` | a number, above 0 | needed | The starting value of A_ITEM |
| column `Difficulty` | a number | needed | The starting value of B_ITEM |
| column `Lower asymptote logit` | a number | needed | The starting value of LC_ITEM |

It writes `Structural parameters`, `Residual parameters`, `Outputs`, `Observe`.

`Ordered logistic items from COMPONENT`, a section of its own. Items scored 1 to 4. The logit of a score above k is A * Disability less the k-th cut; the cuts are C1, C1 + D2 and C1 + D2 + D3. For an item ITEM it writes the parameters A_ITEM, C1_ITEM, D2_ITEM and D3_ITEM.

| Part | Holds | Without it | Says |
| --- | --- | --- | --- |
| row `Disability` | an expression | needed | The latent trait, which every item of the table reads |
| column `Item` | a name | needed | Its name, which its measurement takes |
| column `Discrimination` | a number, above 0 | needed | The starting value of A_ITEM |
| column `First cut` | a number | needed | The starting value of C1_ITEM |
| column `Increment 2` | a number, above 0 | needed | The starting value of D2_ITEM, the second cut less the first |
| column `Increment 3` | a number, above 0 | needed | The starting value of D3_ITEM, the third cut less the second |

It writes `Structural parameters`, `Residual parameters`, `Outputs`, `Observe`.
