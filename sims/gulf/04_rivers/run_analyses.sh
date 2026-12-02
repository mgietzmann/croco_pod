#!/bin/bash
# All agreed 04a analyses (NOTES.md), one after another. The 01-03 scripts read the original grid
# (channels count as land; carved cells keep their old depth there).
cd /workspaces/croco_pod/sims/gulf
R=../04_rivers/04a_rivers
O=04_rivers/04a_rivers
(cd 04_rivers && python analyze_rivers.py 04a_rivers ../03_atmosphere/03a_atmosphere sources_2022-08c) > $O/analyze_rivers.out 2>&1; echo "rivers $?"
(cd 04_rivers && python check_sources.py 04a_rivers ../03_atmosphere/03a_atmosphere sources_2022-08c) > $O/check_sources.out 2>&1; echo "check $?"
(cd 03_atmosphere && python analyze_atmos.py $R) > $O/analyze_atmos.out 2>&1; echo "atmos $?"
(cd 02_currents && python analyze.py ../04_rivers/04a_rivers) > $O/analyze_currents.out 2>&1; echo "currents $?"
T=../../04_rivers/04a_rivers
(cd 01_tides/01a_barotropic && python analyze.py $T > $T/analyze_tides.out 2>&1; echo "tides $?"; python noaa_compare.py $T > $T/noaa.out 2>&1; echo "noaa $?"; python movie_arrows.py $T > $T/movie_arrows.out 2>&1; echo "arrows $?")
echo "all done"
