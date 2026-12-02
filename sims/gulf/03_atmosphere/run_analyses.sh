#!/bin/bash
# All agreed 03a analyses (outputs 1-5 in NOTES.md), one after another.
cd /workspaces/croco_pod/sims/gulf
R=03a_atmosphere
(cd 03_atmosphere && python analyze_atmos.py $R) > 03_atmosphere/$R/analyze_atmos.out 2>&1; echo "atmos $?"
(cd 02_currents && python analyze.py ../03_atmosphere/$R) > 03_atmosphere/$R/analyze_currents.out 2>&1; echo "currents $?"
T=../../03_atmosphere/$R
(cd 01_tides/01a_barotropic && python analyze.py $T > $T/analyze_tides.out 2>&1; echo "tides $?"; python noaa_compare.py $T > $T/noaa.out 2>&1; echo "noaa $?"; python movie_arrows.py $T > $T/movie_arrows.out 2>&1; echo "arrows $?")
echo "all done"
