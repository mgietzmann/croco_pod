#!/bin/bash
# Run one CROCO run folder of a sim, watched:
# ends on log end, dead process, stale log (> 15 min) or a time cap.
# Usage: bash run_dir.sh SIM_NAME STEP_DIR RUN_DIR CAP_S, e.g. sitka_2km_jul 04_rivers 04c_jul15-31 86400   (host side; runs CROCO in the zen_brattain container)
SIM=$1
H=/home/mlarkspur/croco_pod/sims/$SIM/$2
D=/workspaces/croco_pod/sims/$SIM/$2
running() { docker exec zen_brattain pgrep -f "croco croco.in" > /dev/null; }
if running; then echo "another CROCO run is going; not starting"; exit 1; fi
run_one() {
  name=$1; cap=$2
  docker exec -d -w $D/$name zen_brattain bash -c '{ time mpirun -np 12 ./croco croco.in ; } > croco.log 2>&1'
  echo "$SIM $name started $(date -u)"
  sleep 90
  s0=$(date +%s)
  while true; do
    if grep -qE "MAIN: DONE|BLOW UP|ERROR" $H/$name/croco.log; then echo "$name LOG END"; break; fi
    if ! running; then echo "$name PROCESS GONE"; break; fi
    age=$(( $(date +%s) - $(stat -c %Y $H/$name/croco.log) ))
    if [ $age -gt 900 ]; then echo "$name STALE LOG ($age s)"; break; fi
    if [ $(( $(date +%s) - s0 )) -gt $cap ]; then echo "$name CAP"; break; fi
    sleep 60
  done
  sleep 30
  echo "$name ended $(date -u)"
  grep -E "MAIN|BLOW|ERROR" $H/$name/croco.log | tail -3
  grep -A8 "BLOW UP" $H/$name/croco.log | head -10
  grep -q "MAIN: DONE" $H/$name/croco.log
}
run_one $3 $4 || { echo "$3 did not finish"; exit 1; }
echo "ALL DONE $(date -u)"
