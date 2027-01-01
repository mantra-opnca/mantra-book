# Writing Population Modeling and Inference with MANTRA

Write for a colleague who understands a concentration-time plot, has some experience with statistics and is trying to decide how to analyze a study. The reader may be new to MANTRA. Familiarity with the software should never be necessary to follow the scientific argument.

The register sits between an applied pharmacometrics paper and a conversation about the results. Use the precision of a methods section for assumptions and calculations. Give the interpretation the same attention it would receive in a discussion with a colleague. A little dry humor is welcome when it draws attention to a genuine oddity in the analysis.

## Preface and synopsis

Identify the subject and audience in the first sentence or two. Explain what MANTRA does and how the book relates the statistical methods to the software. Describe the assumed background. Leave the details of an individual observation for the chapter where the analysis is developed.

## Start with the analysis

Begin with a specific observation, a troublesome assumption or a decision for which reasonable people might have different preferences. Let the reader see the consequence before introducing terminology. A heading such as “Conditional and marginal likelihoods” makes a better index entry than “What the likelihood hides.”

For example, the individual prediction for P01 at 8 hours was 1.11 mg/L and the concentration was 1.07 mg/L. The agreement is less impressive once the reader realizes the concentration was used to estimate clearance. A second fit without that observation gives the reader a way to judge the influence of the sample. That calculation earns the space it occupies.

Keep the order of the argument natural even if it differs from the order of the commands. A reader should be able to finish the analysis with the material introduced so far. For example, before the chapter on the model language, supply a model package and run the fit directly. Reserve forward references for optional detail. Introduce a definition where someone would need it. Give each substantial topic a primary section. In a later chapter, refer to that section, identify the assumption that has changed and work through the consequence. Retain stable section IDs when renaming headings.

Use the same oral study when it answers the question. Say explicitly when changing a data cut, parameter set, residual model or conditioning assumption. When the oral example would require a contrived explanation, choose another study. End with the last useful inference or unresolved limitation. Omit a recap that merely lists the sections.

## Sentence editing

Prefer the definite article where the referent is obvious. In particular, look for a noun followed almost immediately by “its” or “their” and a second noun. These possessives accumulate surprisingly quickly in descriptions of software. Where ownership changes the meaning, identify the participant or the analysis directly.

| Draft | Revision |
| --- | --- |
| The bundle is checked by comparing the recorded files against its manifest. | `mantra verify-bundle` compares each file with the corresponding entry in the manifest. |
| The model carries its parameter estimates and its covariance block. | The model file contains the parameter estimates and the covariance block. |
| Each subject has their own individual effect. | One random effect on clearance is estimated per participant. |
| The key insight is that the discrepancy matters. | At 8 hours, omitting the concentration increased the prediction by 0.022 mg/L. |
| The method never sees the held-out value. | The concentration was marked as missing before refitting, so the value did not contribute to the likelihood. |
| Two points follow from the figure. | At 30 minutes, doubling clearance changed the predicted concentration by less than 4%. |

Use “we” occasionally when the reader can perform the calculation alongside the author. Use “you” sparingly for an action or caveat. Avoid an invented personal opinion, experience or anecdote. Report work already performed in the past tense, often in the passive voice. Describe what a model assumes, what a command does and what a figure shows in the present tense.

Connect a choice with the reason for it. “Since” and “although” are useful if the clause changes how a reader interprets the result. Several short declarations in succession often conceal one explanation. Conversely, a long sentence containing two unrelated findings needs a full stop. Read the paragraph aloud. There is no target sentence length.

Avoid em dashes, semicolons, colons used for dramatic reveals, conspicuously balanced negations, stock three-part lists and closing aphorisms. Delete phrases such as “it is worth noting,” “crucially,” “in order to” and “plays a pivotal role.” Test whether anything is lost. Replace verbs such as “holds,” “carries” and “keeps” with the precise operation. Write “the report lists 30 participants” or “the time was retained.” Describe the calculation without attributing motives to a method.

## Equations, tables and examples

- Introduce an equation in a sentence and define symbols at first use. Use dollar delimiters for inline math and paired double dollars for display math. Distinguish a random variable from an observation, a parameter from an estimate, and an SD from a variance.
- Specify the units and the population to which a result applies. State what was conditioned on. “Predicted” alone may refer to zero random effects, a conditional mode, an average over a population or a draw with residual error.
- Show one substitution where it helps interpret a formula. Follow an equation with a consequence. Omit a verbal transcription of the equation.
- Use a table for a numerical comparison and a figure where the pattern depends on time or another variable. Name the quantities, units and conditioning in the caption. Give accessible figure text. Put the interpretation in the paragraph.
- Give a working directory, inputs, commands and the output field that answers the question. Protect the supplied inputs from edits. Include a plausible error when the recovery teaches something. Put seeds, checksums, long commands and full precision in the example directory unless needed in the text.

## Evidence and wording that lasts

Ground software claims in the executable behavior, the implementation or contracts, and the applicable validation studies. Name the study and the result it supports in a public evidence note. Include a calculation that can be repeated independently where possible. A reader should be able to understand the check even without the executable. Keep source paths, issue chronology and release history out of the prose.

Write “The request specifies the grid” or “This analysis requires a continuous endpoint.” Avoid “now supports,” “used to require,” “not yet,” planned capabilities and guesses about a subsequent release. State the restriction and the practical consequence. Place version and build identifiers with the reproducibility record. Use past tense freely for the particular data that were simulated or fitted.

Report computed values directly. Qualify extrapolations according to the strength of the evidence. Describe how many subjects or replicates were attempted, how many failed and how failures affect interpretation. Preserve distinctions among missing, censored, excluded, dose and observed records. Specify the statistical target separately from the algorithm. For information calculations declare the expectation, parameter coordinates, random-effect treatment and approximation. Report the actual objective name throughout.

Check a primary source at the passage or equation that supports a claim. Credit tutorials as tutorials. A common acronym alone says little about whether two programs estimate the same quantity. Each comparison needs the relevant conventions and a consequence for the reader.

## Before submitting

1. Read the opening and closing paragraphs together. Check that the result addresses the problem that motivated the example.
2. Search for redundant possessives, generic transitions, repeated caveats and sentences whose only purpose is to announce another sentence. Check captions and headings as well as paragraphs.
3. Compare the edited numbers, signs, units, equations and citations with the source and the previous draft. Run the example from a clean directory and inspect the data and report fields used in the prose.
4. Run `python3 scripts/evergreen.py`. The check identifies common patterns in reader-facing text. It skips fenced commands and excludes this guide because it contains counterexamples. Preserve literal names and quotations when an edit would change their meaning.
5. Inspect the phone layout and PDF for broken math, awkward page breaks and unhelpful references. Follow the [review procedure](../../CONTRIBUTING.md#scientific-review). Writing, editing and rerunning a chapter do not constitute human scientific approval.

## Part epigraphs

Choose a short passage that suggests a connection and leave the connection to the reader. Use the six entries in `epigraphs.json` in part order. Preserve the spelling, punctuation, line breaks in verse and emphasis in the cited edition. Include a link to that edition and a locator that works on paper. Check the speaker and the context in the work itself.

To change a passage, save the HTML of the six cited editions in a temporary folder as `1.html` through `6.html`. Run `python3 scripts/epigraphs.py FOLDER` to match each quotation after the indicated anchor and refresh the verification record. Check the passages in context before committing. The ordinary offline build checks the record and the two rendered editions. A successful text match alone cannot establish attribution.

## Depth of treatment

A section should let the reader carry out the reasoning behind a result. Give the study design and the information available at the time of analysis. Work through the calculation far enough that a reader can reproduce a consequential number. Vary one assumption, compare the result and account for the difference. For a numerical method, distinguish the statistical target, the approximation and the stopping or qualification rule. Explain the failure that would alter the interpretation.

Keep representative commands close to the calculation. Put argument inventories in the command atlas and document lookups in the artifact atlas. Give a reader arriving from a search result enough context to find the inputs and understand the conditions under which a conclusion holds. The existence of a command or a linked example is insufficient treatment of a method.

## Commands in the text

Use inline code for a command name such as `mantra fit` or `job sync`. Give the complete subcommand when identifying an operation. The build links repeated mentions, generated R calls and shell examples to the atlas. Use ordinary quotation marks for a project label that happens to match a command. For an option alone, supply an explicit link to the option under the relevant command. For example, `--fit` has a different meaning in a simulation and in a project plotset. Keep Markdown out of runnable examples. The PDF gives the command links immediately below the listing.
