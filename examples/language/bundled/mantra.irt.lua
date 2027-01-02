-- Items of a scale, a line each: their parameters, their predictors and their measurements.

api_version = 1

local disability = { name = "Disability", key = "disability", type = "expression",
  description = "The latent trait, which every item of the table reads" }

extension = {
  id = "mantra.irt",
  version = "1.0.0",
  description = "Items of a scale that read one latent trait",
  declarations = {
    {
      id = "three_parameter_logistic",
      description = "Items scored 0 or 1. An item's response is 1 with probability expit(A * (Disability - B)), or whatever the disability with a weight whose logit, relative to that response, is LC. For an item ITEM it writes the parameters A_ITEM, B_ITEM and LC_ITEM.",
      heading = "Three parameter logistic items from {component}",
      rows = { disability },
      table = {
        columns = {
          { name = "Item", key = "item", type = "name", description = "Its name, which its measurement takes" },
          { name = "Discrimination", key = "discrimination", type = "number", above = 0,
            description = "The starting value of A_ITEM" },
          { name = "Difficulty", key = "difficulty", type = "number",
            description = "The starting value of B_ITEM" },
          { name = "Lower asymptote logit", key = "asymptote", type = "number",
            description = "The starting value of LC_ITEM" },
        },
      },
      writes = { "Structural parameters", "Residual parameters", "Outputs", "Observe" },
    },
    {
      id = "ordered_logistic",
      description = "Items scored 1 to 4. The logit of a score above k is A * Disability less the k-th cut; the cuts are C1, C1 + D2 and C1 + D2 + D3. For an item ITEM it writes the parameters A_ITEM, C1_ITEM, D2_ITEM and D3_ITEM.",
      heading = "Ordered logistic items from {component}",
      rows = { disability },
      table = {
        columns = {
          { name = "Item", key = "item", type = "name", description = "Its name, which its measurement takes" },
          { name = "Discrimination", key = "discrimination", type = "number", above = 0,
            description = "The starting value of A_ITEM" },
          { name = "First cut", key = "first", type = "number",
            description = "The starting value of C1_ITEM" },
          { name = "Increment 2", key = "second", type = "number", above = 0,
            description = "The starting value of D2_ITEM, the second cut less the first" },
          { name = "Increment 3", key = "third", type = "number", above = 0,
            description = "The starting value of D3_ITEM, the third cut less the second" },
        },
      },
      writes = { "Structural parameters", "Residual parameters", "Outputs", "Observe" },
    },
  },
}

local function observe(out, call, i, item)
  out:section("Observe " .. item .. " from " .. call.names.component, cell(i, "item"))
  out:row("Prediction", "output(" .. item .. ")", cell(i, "item"))
  out:row("Unit", "1", cell(i, "item"))
end

local function three_parameter_logistic(out, call)
  for i, line in ipairs(call.entries) do
    local item = line.item
    out:section("Structural parameters", cell(i, "item"))
    out:parameter("A_" .. item, line.discrimination, "1", "positive", cell(i, "discrimination"))
    out:parameter("B_" .. item, line.difficulty, "1", "real", cell(i, "difficulty"))
    out:section("Residual parameters", cell(i, "item"))
    out:parameter("LC_" .. item, line.asymptote, "1", "real", cell(i, "asymptote"))
  end
  out:section("Outputs")
  for i, line in ipairs(call.entries) do
    out:row(line.item,
      expr("A_" .. line.item) * (call.rows.disability - expr("B_" .. line.item)), cell(i, "item"))
  end
  for i, line in ipairs(call.entries) do
    observe(out, call, i, line.item)
    out:row("Likelihood", "mixed likelihood", cell(i, "item"))
    out:row("Component", "bernoulli(theta = expit(prediction)), reference", cell(i, "item"))
    out:row("Component", "point mass at 1, logit weight LC_" .. line.item, cell(i, "asymptote"))
  end
end

local function ordered_logistic(out, call)
  out:section("Structural parameters")
  for i, line in ipairs(call.entries) do
    out:parameter("A_" .. line.item, line.discrimination, "1", "positive",
      cell(i, "discrimination"))
  end
  out:section("Residual parameters")
  for i, line in ipairs(call.entries) do
    out:parameter("C1_" .. line.item, line.first, "1", "real", cell(i, "first"))
    out:parameter("D2_" .. line.item, line.second, "1", "positive", cell(i, "second"))
    out:parameter("D3_" .. line.item, line.third, "1", "positive", cell(i, "third"))
  end
  out:section("Outputs")
  for i, line in ipairs(call.entries) do
    out:row(line.item, expr("A_" .. line.item) * call.rows.disability, cell(i, "item"))
  end
  for i, line in ipairs(call.entries) do
    local item = line.item
    observe(out, call, i, item)
    out:row("Likelihood", "ordered_logistic(c1 = C1_" .. item .. ", d2 = D2_" .. item ..
      ", d3 = D3_" .. item .. ", eta = prediction)", cell(i, "item"))
  end
end

function expand(out, call)
  if call.declaration == "ordered_logistic" then
    ordered_logistic(out, call)
  else
    three_parameter_logistic(out, call)
  end
end
