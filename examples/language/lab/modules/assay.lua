api_version = 1

extension = {
  id = "lab.assay",
  version = "1.0.0",
  description = "Constant SD in the observation unit",
  declarations = {
    {
      id = "additive",
      description = "Normal error with a common SD",
      heading = "Constant assay error",
      within = "Observe",
      rows = {
        { name = "Scale", key = "scale", type = "name" },
      },
      writes = { "Likelihood", "sigma_add" },
    },
  },
}

function expand(out, call)
  out:row("Likelihood", "additive normal")
  out:row("sigma_add", call.rows.scale, "scale")
end
