api_version = 1

extension = {
  id = "lab.exponential",
  version = "1.0.0",
  description = "An individual parameter with one normal effect on its log",
  declarations = {
    {
      id = "lognormal",
      description = "P = TV * exp(E)",
      heading = "Lognormal parameter {name}",
      within = "Individual parameters",
      rows = {
        { name = "Typical", key = "typical", type = "expression" },
        { name = "Unit", key = "unit", type = "unit" },
        { name = "Effect", key = "effect", type = "name" },
      },
      writes = { "clearance" },
    },
  },
}

function expand(out, call)
  local value = call.rows.typical * ("exp(" .. call.rows.effect .. ")")
  out:row(call.names.name, value .. " [" .. call.rows.unit .. "]", "typical")
end
