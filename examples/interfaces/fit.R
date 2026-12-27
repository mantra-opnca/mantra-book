# From the book root, run each package in a separate R process.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2L, args[1] %in% c("mantra", "mantralite"))
package <- args[1]
library(package, character.only = TRUE)
if (package == "mantralite") {
  stopifnot(mantra_cli_available())
  print(mantra_cli_info())
}
dir.create(args[2], recursive = TRUE, showWarnings = FALSE)
bundle <- file.path(args[2], paste0("bundle-", package))
fit <- mantra_fit("examples/oral/model.json", "examples/oral/events.json",
                  threads = 1, max_iterations = 100, bundle = bundle)
stopifnot(mantra_verify_bundle(bundle)$valid, fit$converged,
          fit$population_evaluation$failed_subjects == 0,
          fit$uncertainty$qualification$qualified,
          abs(fit$objective + 197.329445) < 1e-5)
cl <- Filter(function(p) p$id == "CL", fit$model$parameters)
stopifnot(length(cl) == 1L, abs(cl[[1]]$value - 5.054175) < 1e-5)
print(c(clearance = cl[[1]]$value, objective = fit$objective))
if (package == "mantralite") print(mantra_parameters(fit))
writeBin(charToRaw(attr(fit, "json")), file.path(args[2], paste0(package, ".json")))
