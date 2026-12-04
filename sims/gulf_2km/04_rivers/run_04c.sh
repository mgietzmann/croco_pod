#!/bin/bash
# Start 04c (15 days) once 04b has ended cleanly (MAIN: DONE, no BLOW UP); user, 2026-12-04:
# "so long as things don't blow up feel free to run a 10-15 day run afterwards".
cd /workspaces/croco_pod/sims/gulf_2km/04_rivers
while pgrep -x croco > /dev/null; do sleep 60; done
if grep -q "MAIN: DONE" 04b_susitna/croco.log && ! grep -q "BLOW" 04b_susitna/croco.log; then
  echo "$(date -u) 04b clean, starting 04c"
  cd 04c_15days && (time mpirun -np 12 ./croco croco.in) > croco.log 2>&1
  echo "$(date -u) 04c ended: $(grep -E 'MAIN: DONE|BLOW' croco.log | head -1)"
else
  echo "$(date -u) 04b did not end cleanly: 04c not started"
fi
