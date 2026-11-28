---
name: amchitka-run-cost
description: Measured CROCO NBQ cost on the user's M1 Air (Nov 2026) and the 20 m x 2 m shakedown sim
metadata:
  type: project
---

Measured 2026-11-24 on the user's 16 GB fanless M1 MacBook Air (4P+4E), Docker limit 11 GB, Mac memory pressure green, 10-step runs:
- `sims/amchitka` (10 m x 1 m, MMm0=1): 4 ranks best, 3.18 s/step (~38 h per half K1 cycle, no output), 7.0 GiB static. Fast steps are ~72% of cost, so a bigger dt saves at most 28%. Sharing the M1 across 4 processes costs ~2.5x. 8 ranks is slower than 4.
- `sims/amchitka_20m` (20 m x 2 m, dt=2, 4 ranks, 1.76 GiB): 0.87 s/step (~5.2 h per half cycle, no output). rx1 = 13.6. Built by its make_inputs.sh, which calls ../amchitka/prepro scripts.

**Why:** User chose the 20 m shakedown first to find setup problems cheaply; full grid afterwards. Not checked: thermal throttling over hours.
**How to apply:** Check Mac memory pressure before trusting timings. sims/amchitka/param.h still has NP_XI=8; use 4. croco.in NWRT=32 must be raised before long runs. WENO5, UV/TS_MIX_GEO and NEW_S_COORD still await the user's explicit OK. Status: [[realistic-sim-tracking-plan]]; rule: [[ask-before-running]].
