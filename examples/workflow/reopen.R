library(mantra)
decision <- mantra_project_show(project = "reopened", id = "selected")
attempt <- decision$manifest$outcome$attempt_id
fit <- mantra_project_artifact(project = "reopened", id = attempt,
                               kind = "fit_estimates")
stopifnot(fit$converged, abs(fit$objective + 197.329445) < 1e-5)
print(fit$objective)
