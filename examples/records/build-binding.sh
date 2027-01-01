#!/bin/sh
# Run in a new directory containing corrected.csv. Keep the edit receipts in edits.log.
set -eu

draft=oral.draft.json
mantra document new --schema data-binding --draft "$draft" > edits.log
mantra document set "$draft" /id --string oral-records >> edits.log
mantra document set "$draft" /columns/id --string PT >> edits.log
mantra document set "$draft" /columns/time --string MIN >> edits.log
mantra document set "$draft" /columns/evid --string TYPE >> edits.log
mantra document set "$draft" /event_codes/S --string observation >> edits.log
mantra document set "$draft" /event_codes/D --string dose >> edits.log

mantra document set "$draft" /columns/amt --string DOSE >> edits.log
mantra document set "$draft" /columns/dv --string CONC >> edits.log
mantra document set "$draft" /columns/order --string SEQ >> edits.log
mantra document set "$draft" /default_route --string extravascular >> edits.log
mantra document set "$draft" /columns/exclusion_reason --string EXCLUDE >> edits.log
mantra document set "$draft" /columns/mdv --string MISS >> edits.log
mantra document set "$draft" /columns/cens --string BLQ >> edits.log
mantra document set "$draft" /columns/lloq --string LIMIT >> edits.log

for path in /mdv_mapping /cens_mapping
do
  mantra document choose "$draft" "$path" BooleanStateMapping >> edits.log
  mantra document insert "$draft" "$path/true_values/-" --string 1 >> edits.log
  mantra document insert "$draft" "$path/false_values/-" --string 0 >> edits.log
done

convert_units() {
  mantra document set "$draft" "$1/source_unit" --string "$2" >> edits.log
  mantra document set "$draft" "$1/canonical_unit" --string "$3" >> edits.log
  mantra document set "$draft" "$1/factor" --number "$4" >> edits.log
}
convert_units /units/time min h 0.016666666666666666
convert_units /units/amount mg mg 1
convert_units /units/concentration ng/mL mg/L 0.001
convert_units /units/rate mg/h mg/h 1

numeric_column() {
  mantra document insert "$draft" "$1/-" --object >> edits.log
  mantra document set "$draft" "$1/0/column" --string "$2" >> edits.log
  decl="$1/0/declaration"
  mantra document set "$draft" "$decl/id" --string "$2" >> edits.log
  mantra document choose "$draft" "$decl/value" numeric >> edits.log
  mantra document set "$draft" "$decl/value/unit" --string "$3" >> edits.log
  mantra document choose "$draft" "$decl/missingness" forbidden >> edits.log
  mantra document choose "$draft" "$1/0/unit_conversion" \
    MultiplicativeUnitConversion >> edits.log
  convert_units "$1/0/unit_conversion" "$3" "$3" 1
}
numeric_column /covariate_columns WT kg
numeric_column /series_columns CRCL mL/min

mantra document status "$draft" --context data=corrected.csv --format text
mantra document export "$draft" --context data=corrected.csv \
  --output binding.json
mantra bind-data corrected.csv --binding binding.json \
  --output study.json --report-output report.json
mantra validate-data study.json
