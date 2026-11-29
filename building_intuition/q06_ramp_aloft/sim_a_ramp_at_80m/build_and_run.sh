#!/bin/bash
./jobcomp --jobs 8 > jobcomp.log 2>&1; tail -5 jobcomp.log
(time ./croco croco.in) > croco.log 2>&1; tail -8 croco.log