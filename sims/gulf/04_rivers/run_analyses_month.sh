#!/bin/bash
# Analyses of the 31-day 04a run (04a_rivers/month): the 01-03 scripts as they are (any length),
# analyze_rivers (vs 03a over the 10 days both have, then vs GLORYS for the month), and the
# salinity movie with 25 h mean current directions.
cd /workspaces/croco_pod/sims/gulf
M=04a_rivers/month
O=04_rivers/$M
(cd 04_rivers && python analyze_rivers.py $M ../03_atmosphere/03a_atmosphere sources_2022-08c) > $O/analyze_rivers.out 2>&1; echo "rivers $?"
(cd 04_rivers && python salinity_movie.py $M sources_2022-08c --tide-mean) > $O/salinity_movie.out 2>&1; echo "movie $?"
(cd 03_atmosphere && python analyze_atmos.py ../04_rivers/$M) > $O/analyze_atmos.out 2>&1; echo "atmos $?"
(cd 02_currents && python analyze.py ../04_rivers/$M) > $O/analyze_currents.out 2>&1; echo "currents $?"
T=../../04_rivers/$M
(cd 01_tides/01a_barotropic && python analyze.py $T > $T/analyze_tides.out 2>&1; echo "tides $?"; python noaa_compare.py $T > $T/noaa.out 2>&1; echo "noaa $?"; python movie_arrows.py $T > $T/movie_arrows.out 2>&1; echo "arrows $?")
echo "all done"
