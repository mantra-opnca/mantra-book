# Writing and review

Start from the chapter issue in the [roadmap](https://github.com/mantra-opnca/mantra-book/issues/1). Chapter order, titles, stages and issue numbers are in `contents.json`. Use stable section IDs. The HTML book lists every section. The PDF includes the body once a chapter leaves the Outline stage.

## Writing

Read the [book writing guide](docs/editorial/writing.md) before drafting or editing a chapter. It covers voice, examples, evidence, evergreen wording and the final editorial checks.

## Scientific review

The stage (Outline, Draft, In review or Complete) is independent of approval. A human reviewer reads the chapter, verifies the evidence and considers the interpretation. Only the owner or a scientific reviewer explicitly added by the owner to `approved_reviewers` in `reviews.json` can sign off. Changes to that list and the verification code require owner review.

1. Run `python3 scripts/reviews.py` on the exact version read. Each digest covers the chapter key, title, text and registered dependencies. Register each new chapter's examples, evidence and figures in the `evidence` list in `contents.json` and add a regression test.
2. From the reviewer's GitHub account, comment on the chapter issue with exactly `I approve the scientific content of KEY at DIGEST.` replacing both placeholders. An automated agent must never post this statement.
3. Record the numeric comment ID (from the comment link) under the chapter key in `reviews.json` → `comments`. The build reads the public GitHub comment, checks the account, issue and digest, and reports the last edit date. Retain earlier comments as history. Withdraw an approval by removing its ID from this file.
4. Verify the notice in the chapter, index and PDF. Any change to reviewed content flags a new review. A change to the shared theme alone leaves the review intact. A missing or invalid linked comment fails the build.

Keep review and execution records separate. After changing study files, repeat the analysis, review the output, regenerate the figure and run `python3 scripts/check_examples.py --record` with a compatible MANTRA executable. Only the example checks are updated. The book has no dependency on a checkout of MANTRA.
