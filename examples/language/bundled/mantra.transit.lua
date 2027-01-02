-- A chain of compartments in series, each left at the same rate (Friberg's maturation chain).

api_version = 1

extension = {
  id = "mantra.transit",
  version = "1.0.0",
  description = "A chain of transit compartments between two states",
  declarations = {
    {
      id = "transit",
      description = "Compartments PREFIX1, PREFIX2, ... in series from SOURCE to DESTINATION, each left at one rate. It writes the compartments and the whole equation of DESTINATION; what leaves SOURCE stays the author's.",
      heading = "Transit {prefix} from {source} to {destination}",
      within = "Differential equations",
      rows = {
        { name = "Compartments", key = "compartments", type = "integer", minimum = 1,
          description = "How many there are between the two states" },
        { name = "Rate", key = "rate", type = "expression",
          description = "The rate each is left at, in 1/time" },
        { name = "Initial", key = "initial", type = "expression",
          description = "The amount each begins with: a number or an individual parameter" },
        { name = "Unit", key = "unit", type = "unit", description = "The unit of their amount" },
      },
      writes = { "State", "Initial", "derivative" },
    },
  },
}

function expand(out, call)
  local names, a = call.names, call.rows
  local previous = names.source
  for i = 1, a.compartments do
    local current = names.prefix .. i
    out:line("State " .. current .. " [" .. a.unit .. "]", "compartments")
    out:row("Initial " .. current, a.initial, "initial")
    out:row("d(" .. current .. ")/dt", a.rate * (expr(previous) - expr(current)), "rate")
    previous = current
  end
  out:row("d(" .. names.destination .. ")/dt",
    a.rate * (expr(previous) - expr(names.destination)), "rate")
end
