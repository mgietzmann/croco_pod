#!/bin/bash
# Run a sim's 04a (3-day river test) and, if it ends with MAIN: DONE, its 04b month; each watched:
# ends on log end, dead process, stale log (> 15 min) or a time cap.
# Usage: bash run_04.sh SIM_NAME   (host side; runs CROCO in the zen_brattain container)
SIM=$1
H=/home/mlarkspur/croco_pod/sims/$SIM/04_rivers
D=/workspaces/croco_pod/sims/$SIM/04_rivers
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
run_one 04a_rivers 14400 || { echo "04a did not finish: month not started"; exit 1; }
run_one 04b_month 86400 || { echo "04b did not finish"; exit 1; }
echo "ALL DONE $(date -u)"
