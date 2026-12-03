#!/bin/bash
# 04d (04a + TS_HADV_RSUP3, DIAGNOSTICS_TS), 10 days, then its Cook Inlet analyses vs 04a.
cd /workspaces/croco_pod/sims/gulf/04_rivers/04d_rsup3
{ time mpirun -np 6 ./croco croco.in ; } > croco.log 2>&1
echo "run $? $(grep -c 'MAIN: DONE' croco.log)"
cd /workspaces/croco_pod/sims/gulf/04_rivers
R=04d_rsup3
python cook_exchange.py $R ../03_atmosphere/03a_atmosphere sources_2022-08c > $R/cook_exchange.out 2>&1; echo "exchange $?"
python salt_budget.py $R sources_2022-08c > $R/salt_budget.out 2>&1; echo "salt budget $?"
python compare_cook.py sources_2022-08c 04a=04a_rivers 04d=$R > $R/compare_cook.out 2>&1; echo "compare $?"
python cook_movie.py $R/cook_movie.mp4 04a=04a_rivers:sources_2022-08c 04d=$R:sources_2022-08c > $R/cook_movie.out 2>&1; echo "movie $?"
python analyze_rivers.py $R ../03_atmosphere/03a_atmosphere sources_2022-08c > $R/analyze_rivers.out 2>&1; echo "rivers $?"
echo "all done"
