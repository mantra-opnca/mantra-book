# Every readable row of a `.mantra` document

This page is generated from the reader's own table; do not edit it. `docs/model-text.md` explains the
language and is the page to read first. To write this one again:

```sh
mantra dsl reference > docs/model-text-reference.md
```

Capitals stand for what you write: `NAME` or `A, B` for names, `N` for a number, `EXPRESSION` for any
expression, `LOGIT` for a number, a residual parameter or an expression, `[UNIT]` for a unit in its
brackets. Words between slashes are alternatives. `ANCHOR`, `ACTION` and `LAW` are phrases with their
own lists at the end, and `VALUE` is a value written as `mantra model` writes it, `tag(field = value)`.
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

## Beside the model

These sections are in no package. A request without a name goes with every build; one with a name, and
every recipe, goes with the builds that select it. `Default build = NAME` stands above the first heading.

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
Mean = N, N
SD = N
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
```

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

## Diagnostic codes

A code is stable and its message is not. `unread_CLASS` is the one family not listed: a warning
that nothing reads a declaration of that class.

| Code | Meaning |
| --- | --- |
| `ambiguous_name` | An expression reads a bare name that two classes share. Say which: `fixed(CL)`, `individual(CL)`. |
| `compiler` | The compiler refuses the model. The message is its own. |
| `covariance` | A covariance row is not between two effects, or `Other covariances` is not 0. |
| `covariance_not_stated` | A covariance that will be estimated has no starting value. |
| `covariate` | A row under `Covariates` is not `NAME imputation = RULE`. |
| `duplicate_declaration` | A name is declared twice in one class. Both places are given. |
| `duplicate_derivative` | A state has two equations. |
| `duplicate_field` | Two rows say the same thing. |
| `duplicate_model` | There are two `Model` headings. |
| `duplicate_section` | A section a model has once is given twice. |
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
| `prior` | A prior cannot be used on the built model. The message is the prior's own check. |
| `recipe` | A recipe could not be carried out. The message is that of what runs it. |
| `reserved_name` | A section is named `base` or `none`, which a `Build` row reads as something else. |
| `resolved_value` | Note: the package stores a value in another form than it was given, such as an SD as a variance. |
| `structural_zero` | A covariance is given between two groups the structure keeps apart. |
| `structure` | A `Structure` is neither `dense` nor `blocks (A, B), (C)`. |
| `structure_not_stated` | A block of two or more effects does not say how they vary together. |
| `unclosed_bracket` | A bracket is open at the end of a row. |
| `undeclared_name` | Nothing declares the name. It is never taken for a covariate. |
| `unfinished_row` | A row ends with an operator, a comma or `=`. |
| `unknown_build` | `Default build` or `Model` names nothing in the document. |
| `unknown_domain` | The words after a parameter's unit are no domain. |
| `unknown_field` | The section has no such row. The message lists those it has. |
| `unknown_heading` | A line looks like a heading and is none. |
| `unknown_section` | A `Build` row names a section the document does not have. |
| `unknown_word` | A value is not one of the words the row takes. |
| `unreadable` | A value or an expression cannot be read. The message says where it stopped. |
| `unselected` | Warning: no build selects a named request or recipe. |
| `unsupported` | The document says something this version of the language has no form for. |
| `unverified_unit` | Note: the compiler could not check a unit, usually because a covariate declares none. |
| `wrong_class` | The name is declared, but as something the row cannot read. |
