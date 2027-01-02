-- What a measurement is in each state of a hidden chain, as one table.

api_version = 1

extension = {
  id = "mantra.hmm",
  version = "1.0.0",
  description = "Normal emissions of a shared hidden Markov chain",
  declarations = {
    {
      id = "gaussian_emissions",
      description = "The measurement is normal in each state of the hidden chain CHAIN, with the mean and the SD of its line. The chain itself is a `Hidden Markov chain` section.",
      heading = "Gaussian emissions from {chain}",
      within = "Observe",
      table = {
        columns = {
          { name = "State", key = "state", type = "name", description = "A state of the chain" },
          { name = "Mean", key = "mean", type = "expression", default = "prediction",
            description = "Its mean, which may read `prediction`" },
          { name = "SD", key = "sd", type = "expression", description = "Its standard deviation" },
        },
      },
      writes = { "Likelihood", "Chain", "Emissions" },
    },
  },
}

function expand(out, call)
  out:row("Likelihood", "hidden markov member")
  out:row("Chain", call.names.chain)
  out:group("Emissions")
  for i, line in ipairs(call.entries) do
    out:row(line.state, "normal(mu = " .. line.mean .. ", sigma = " .. line.sd .. ")",
      cell(i, "state"))
  end
end
