#!/bin/bash
# Overnight: 04b month run (04a + TNU2 1000 m2/s, DIAGNOSTICS_TS), then its analyses.
cd /workspaces/croco_pod/sims/gulf/04_rivers/04b_tnu2
{ time mpirun -np 6 ./croco croco.in ; } > croco.log 2>&1
echo "run $? $(grep -c 'MAIN: DONE' croco.log)"
cd /workspaces/croco_pod/sims/gulf/04_rivers
R=04b_tnu2
python cook_exchange.py $R ../03_atmosphere/03a_atmosphere sources_2022-08c > $R/cook_exchange.out 2>&1; echo "exchange $?"
python salt_budget.py $R sources_2022-08c > $R/salt_budget.out 2>&1; echo "salt budget $?"
python analyze_rivers.py $R ../03_atmosphere/03a_atmosphere sources_2022-08c > $R/analyze_rivers.out 2>&1; echo "rivers $?"
python salinity_movie.py $R sources_2022-08c --tide-mean > $R/salinity_movie.out 2>&1; echo "movie $?"
T=../../04_rivers/$R
(cd ../01_tides/01a_barotropic && python noaa_compare.py $T > $T/noaa.out 2>&1; echo "noaa $?")
(cd ../02_currents && python analyze.py ../04_rivers/$R > ../04_rivers/$R/analyze_currents.out 2>&1; echo "currents $?")
echo "all done"
