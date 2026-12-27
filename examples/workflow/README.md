# Project, execution and reporting

From the book root, run `python3 examples/workflow/check.py .build/lesson` with MANTRA and the Unix `false` command on PATH. Create .build first. Choose an unused path. Without a path the example runs in a temporary directory. Add `--r` to check the imported decision and fit with R and the mantra package.

The project example checks discovery, correction and recomputation of a synthetic dose, two starting values, a one-iteration fit and a refused posterior sampler. A sixth attempt repeats the selected fit on four threads. Only the thread declaration differs in the fit estimates. The offline site profile executes the local command false. It has no network destination and submits nothing.

The project, job and execution contracts distinguish the record of an attempt from the scientific result. The agent proposal in the text illustrates the terminal workspace protocol. The local example runs no agent. The strict and relaxed execution validation studies supply the tolerance comparisons.

The plotset example checks the source attempt for each rendering of the observations and compares the PNG with the recorded digest before and after importing the archive. The deliberately omitted visual predictive check requires separate simulation inputs. The plotset validation studies describe how the source, theme, rendering and exports are recorded. The example leaves all figures in draft.

The report and directories are local. Run records can contain user names, paths, machine information and analysis data. Inspect the archive before sharing any material.

## Parallel execution

From the book root, `python3 examples/workflow/threads.py --threads 1 2 4 8 --repeats 3` compares complete CLI results and prints median elapsed time, speedup and efficiency. The script requires the one-thread control. It compares every repetition to the same reference for each method. Times include process startup and writing the result. There is no minimum speedup requirement for this short oral study.

For the independent 300-participant benchmark add `--source PATH_TO_MANTRA` to verify the reported measurements against `validation/parallel/reports/parallel_scaling_report.json` and `parallel_verification_summary.json`. The study times a population evaluation and one gradient and observed Hessian calculation separately. The optimizer measurements have a separate workload per configuration. The thread pool and ordered return rules are in `mantra-exec`, the numerical modes in the execution contract and the keyed chain and simulation streams in the respective analysis guides.
