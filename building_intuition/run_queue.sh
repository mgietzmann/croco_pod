#!/bin/bash
# Run the given sim folders one after another: build, run, analyze, movie.
# A failed sim is logged and the next one starts. Log: queue.log in this folder.
# Usage: ./run_queue.sh qNN_name/sim_x_name ...
cd "$(dirname "$0")" || exit 1
root=$PWD
for s in "$@"; do
    cd "$root/$s" || { echo "$(date '+%F %T') MISSING $s" >> "$root/queue.log"; continue; }
    echo "$(date '+%F %T') START $s" >> "$root/queue.log"
    ./build_and_run.sh > run.log 2>&1
    if grep -q "MAIN: DONE" croco.log; then status=DONE; else status=FAILED; fi
    real=$(grep "^real" croco.log | tail -1 | awk '{print $2}')
    python analyze.py > analyze.log 2>&1 || status="$status (analysis failed)"
    u=$(grep -m1 '^U = ' make_inputs.py | awk '{print $3}')
    h0=$(grep -m1 '^H0 = ' make_inputs.py | awk '{print $3}')
    wmax=$(python -c "print(max(1e-5, 1.3 * $u * 0.03927 * $h0))")
    python make_w_movie.py khinst_his.nc w.mp4 --wmax "$wmax" --fps 12 > movie.log 2>&1
    echo "$(date '+%F %T') $status $s real=$real" >> "$root/queue.log"
done
echo "$(date '+%F %T') QUEUE END" >> "$root/queue.log"
