# Writing and review

Start from the chapter issue in the [roadmap](https://github.com/mantra-opnca/mantra-book/issues/1). Chapter order, titles, stages and issue numbers are in `contents.json`. Use stable section IDs. The HTML book lists every section. The PDF includes the body once a chapter leaves the Outline stage.

## Scientific writing

Introduce the applied problem before the general formulation. Define terms as they arise, give the reason for a modeling decision, and report what was done in the past tense. State an assumption once, where it matters. Use the oral PK example where applicable. Link to earlier definitions and distinguish assumptions, estimates, interpretations and limitations.

Ground every software claim in MANTRA source or documentation and applicable validation evidence. Record the named contract or study, what was checked, the version and the observable result. Use public, redistributable inputs. Avoid internal links, source excerpts and development history. Record unavailable or research-only workflows as such. A regression test alone does not establish scientific validity.

Cite primary sources beside method claims and indicate the role of tutorials. Keep statistical targets separate from optimizers. Declare the expectation, chart, random-effect treatment and approximation of any information operator. Preserve all record states, failed subjects and failed replicates in the accounting. Do not infer equivalence across software from a method name. Use dollar delimiters for inline and display math.

## Evergreen prose

Describe the inputs a method accepts and the results it returns in the present tense. Keep release history and proposals in the issue tracker. Report the procedures and observations of a particular study in the past tense. Put version details in the evidence note. The prose check runs during every build and can also be run with `python3 scripts/evergreen.py`. It identifies common phrases in the source and the assembled chapters. Reviewers still check whether claims match the implementation and evidence.

## Scientific review

The stage (Outline, Draft, In review or Complete) is independent of approval. A human reviewer reads the chapter, verifies the evidence and considers the interpretation. Only the owner or a scientific reviewer explicitly added by the owner to `approved_reviewers` in `reviews.json` can sign off. Changes to that list and the verification code require owner review.

1. Run `python3 scripts/reviews.py` on the exact version read. Each digest covers the chapter key, title, text and registered dependencies. Register each new chapter's examples, evidence and figures in `dependencies` and add a regression test.
2. From the reviewer's GitHub account, comment on the chapter issue with exactly `I approve the scientific content of KEY at DIGEST.` replacing both placeholders. An automated agent must never post this statement.
3. Record the numeric comment ID (from the comment link) under the chapter key in `reviews.json` → `comments`. The build reads the public GitHub comment, checks the account, issue and digest, and reports the last edit date. Retain earlier comments as history. Withdraw an approval by removing its ID from this file.
4. Verify the notice in the chapter, index and PDF. Any change to reviewed content flags a new review. A change to the shared theme alone leaves the review intact. A missing or invalid linked comment fails the build.

Keep review and execution records separate. After changing study files, repeat the analysis, review the output, regenerate the figure and update the recorded example fingerprint only after verification. The book has no dependency on a checkout of MANTRA.
