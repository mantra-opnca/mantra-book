#!/bin/sh
# Run in a fresh directory containing profile.csv.
set -eu

# start
d=visits.draft
mantra document new --schema plot-spec --draft "$d"
mantra document set "$d" /title --string \
  "Measured concentrations in P01"
mantra document set "$d" /analysis --string "Oral study"
mantra document choose "$d" /provenance/builder BuilderId
mantra document set "$d" /provenance/builder/name --string \
  custom.sh
mantra document set "$d" /provenance/builder/version --string 1
mantra document insert "$d" /provenance/sources/- --object
mantra document set "$d" /provenance/sources/0/kind --string csv
mantra document set "$d" /provenance/sources/0/id --string \
  profile.csv

# axes
mantra document choose "$d" /x continuous
mantra document set "$d" /x/label --string "Time after dose"
mantra document set "$d" /x/unit --string h
mantra document choose "$d" /y continuous
mantra document set "$d" /y/label --string Concentration
mantra document set "$d" /y/unit --string mg/L

# columns
mantra document insert "$d" /tables/- --object
mantra document set "$d" /tables/0/id --string visits
cols=/tables/0/columns
column() {
  mantra document insert "$d" "$cols/-" --object
  mantra document set "$d" "$cols/$1/name" --string "$2"
  mantra document choose "$d" "$cols/$1/values" number
}
column 0 hour
column 1 p10
column 2 median
column 3 p90
column 4 P01

# rows
value() {
  mantra document insert "$d" "$cols/$1/values/data/-" --number \
    "$2"
}
load_visits() {
  read -r header
  test "$header" = "hour,p10,median,p90,P01" || {
    echo "Expected hour,p10,median,p90,P01" >&2
    return 1
  }
  while IFS=, read -r hour low middle high measured
  do
    value 0 "$hour"
    value 1 "$low"
    value 2 "$middle"
    value 3 "$high"
    value 4 "$measured"
  done
}
load_visits < profile.csv

# points
p=/layers/0
mantra document insert "$d" /layers/- --object
mantra document set "$d" "$p/id" --string individual
mantra document set "$d" "$p/name" --string P01
mantra document set "$d" "$p/table" --string visits
mantra document set "$d" "$p/role" --string observed
mantra document choose "$d" "$p/geom" point
mantra document set "$d" "$p/mapping/x" --string hour
mantra document set "$d" "$p/mapping/y" --string P01

# first
mantra document export "$d" --output dots.spec.json
mantra plot validate dots.spec.json
mantra plot render dots.spec.json --format svg \
  --width 860 --height 540 --output dots.svg

# median
mantra document set "$d" /title --string "P01 and the cohort"
mantra document insert "$d" /layers/0 --object
mantra document set "$d" "$p/id" --string center
mantra document set "$d" "$p/name" --string "Visit median"
mantra document set "$d" "$p/table" --string visits
mantra document set "$d" "$p/role" --string observed_statistic
mantra document choose "$d" "$p/geom" line
mantra document set "$d" "$p/mapping/x" --string hour
mantra document set "$d" "$p/mapping/y" --string median

# band
mantra document insert "$d" /layers/0 --object
mantra document set "$d" "$p/id" --string range
mantra document set "$d" "$p/name" --string \
  "10th to 90th percentile"
mantra document set "$d" "$p/table" --string visits
mantra document set "$d" "$p/role" --string distribution
mantra document choose "$d" "$p/geom" ribbon
mantra document set "$d" "$p/opacity" --number 0.23
mantra document set "$d" "$p/mapping/x" --string hour
mantra document set "$d" "$p/mapping/ymin" --string p10
mantra document set "$d" "$p/mapping/ymax" --string p90

# interval
i=$p/interval
mantra document choose "$d" "$i" IntervalDefinition
mantra document set "$d" "$i/description" --string \
  "Central 80% of observed concentrations by visit"
mantra document set "$d" "$i/source" --string \
  "Empirical percentiles"
mantra document set "$d" "$i/level" --number 0.8
mantra document set "$d" "$i/scale" --string natural
mantra document choose "$d" "$i/qualification" not_stated

# final
mantra document export "$d" --output cohort.spec.json
mantra plot validate cohort.spec.json
mantra plot render cohort.spec.json --format svg \
  --width 860 --height 540 --output cohort.svg
