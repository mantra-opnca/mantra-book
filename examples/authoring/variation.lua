api_version = 1
module = {
  id = "variation", version = "1.0.0",
  arguments = {
    { name = "parameter", type = "declaration" },
    { name = "target", type = "declaration" },
    { name = "block", type = "declaration" },
    { name = "sd", type = "number", unit = "1" }
  }
}

function expand(context, a)
  assert(a.sd > 0, "Specify a positive log-scale SD")
  local effect = context.namespace .. "_eta"
  return {
    { kind = "add_random_effect", effect = effect,
      block = a.block, variance = a.sd * a.sd },
    { kind = "set_expression", individual = a.target,
      expression = {
        expression_text = a.parameter .. " * exp(" .. effect .. ")"
      } }
  }
end
