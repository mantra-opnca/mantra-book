set -e
mkdir results
mantra pbpk compile adult_reduced.system.json demo_iv.model.json \
  --compound demo_iv.compound.json --certificate results/map.json \
  --output results/iv.json
mantra pbpk audit adult_reduced.system.json demo_iv.model.json \
  --compound demo_iv.compound.json --protocol demo_iv.protocol.json \
  --output results/audit.json
mantra pbpk trial adult_reduced.system.json demo_iv.model.json \
  demo_iv.protocol.json --compound demo_iv.compound.json \
  --output results/trial.json
mantra pbpk calibrate adult_reduced.system.json demo_iv.model.json \
  demo_iv.protocol.json demo_iv.measurements.json demo.analysis-request.json \
  --compound demo_iv.compound.json --output results/fit.json
mantra pbpk credibility adult_reduced.system.json demo_iv.model.json \
  demo_iv.protocol.json demo.credibility-plan.json \
  --compound demo_iv.compound.json --output results/checks.json
mantra pbpk population adult_whole_body.system.json demo_oral.model.json \
  demo_oral.protocol.json demo.population.json --compound demo_oral.compound.json \
  --ledger results/ledger.ndjson --output results/cohort.json --threads 2
mantra pbpk trial adult_whole_body.system.json demo_oral.model.json \
  demo_oral.protocol.json --compound demo_oral.compound.json \
  --ledger results/ledger.ndjson --output results/oral.json --threads 2
mantra pbpk trial adult_reduced.system.json demo_ddi.model.json \
  demo_ddi.protocol.json --compound demo_oral.compound.json \
  --compound demo_inhibitor.compound.json --output results/ddi.json
