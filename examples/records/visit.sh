#!/bin/sh
# Run from a fresh directory. Use the oral profile for unit conversions, WT and CRCL.
set -eu
src=$(dirname "$0")
draft=visit.draft.json
edit() {
    action=$1
    shift
    mantra document "$action" "$draft" "$@" >> visit.log
}
field() { edit set "$1" --string "$2"; }

mantra document open --file "$src/binding.json" --draft "$draft" > visit.log
field /id visit
for key in default_route mdv_mapping cens_mapping event_codes columns
do
    edit unset "/$key"
done
field /columns/id ID
field /columns/time MIN
field /columns/order SEQ
field /columns/evid EVID
field /event_codes/1 dose
field /event_codes/0 observation
field /columns/amt AMT
field /columns/dv DV
field /columns/compartment CMT
field /compartment_mappings/1 extravascular
field /compartment_mappings/2 bolus
field /columns/endpoint DVID
field /endpoint_mappings/1 parent
field /endpoint_mappings/2 metabolite

edit insert /dose_tag_columns/- --object
tag=/dose_tag_columns/0
field "$tag/column" FORM
field "$tag/declaration/id" formulation
edit choose "$tag/declaration/missingness" forbidden
for level in tablet solution injection
do
    edit insert "$tag/declaration/levels/-" --string "$level"
done
field "$tag/level_codes/T" tablet
field "$tag/level_codes/S" solution
field "$tag/level_codes/I" injection

edit insert /record_value_columns/- --object
sd=/record_value_columns/0
field "$sd/column" SD
field "$sd/declaration/id" assay_sd
edit choose "$sd/declaration/value" numeric
field "$sd/declaration/value/unit" mg/L
edit choose "$sd/declaration/missingness" forbidden
field "$sd/unit_conversion/source_unit" ng/mL
field "$sd/unit_conversion/canonical_unit" mg/L
edit set "$sd/unit_conversion/factor" --number 0.001

mantra document export "$draft" --context data="$src/visit.csv" --output visit.binding.json
mantra bind-data "$src/visit.csv" --binding visit.binding.json \
  --output visit.json --report-output visit.report.json
mantra validate-data visit.json
