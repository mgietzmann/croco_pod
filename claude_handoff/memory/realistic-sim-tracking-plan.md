---
name: realistic-sim-tracking-plan
description: Amchitka Pass lee-wave run (Abe & Nakamura 2013) in sims/amchitka plus KH_INST baseline in sims/kh_inst — status and next steps
metadata:
  node_type: memory
  type: project
  originSessionId: c4396350-4276-4154-aafa-12300d8e82db
  modified: 2026-11-23T15:23:19.146Z
---

Since 2026-11-22 the user is reproducing Abe & Nakamura (2013, JGR 118:316), exp 11 (constant viscosity), 2D-V nonhydrostatic K1 lee waves over the Amchitka Pass sill, in `sims/amchitka/` (one folder per sim, not `CONFIGS/`). `Notes.md` there holds the user's reading list; add to it only when asked.

State as of 2026-11-23:
- Case key is REGIONAL (block rewritten in the folder's cppdefs.h). INTERNAL was dropped because it hard-wires an M2 body force (step2d.F, step3d_fast.F). See [[reuse-test-case-keys]].
- param.h: LLm0=1400 (150+1100+150), MMm0=1, N=1100, NP_XI=8, NP_ETA=1.
- Inputs come from prepro/*.py (grid, ini, bry; NEW_S_COORD, theta 0/0, hc=1e16). The user reran them for MMm0=1. **The croco binary has NOT been recompiled since MMm0=1.**
- croco.in: dt=1, NDTFAST=30, CSOUND_NBQ=100, VISC2_NBQ=100, NTIMES=60 (timing). Exp 11 viscosities. bottom_drag 0 0 1e-3 0 0.1.
- Unapproved choices still in the cppdefs block, which the user hasn't confirmed: NEW_S_COORD (they did rerun the scripts with it), UV_MIX_GEO/TS_MIX_GEO, WENO5 everywhere.
- Memory: MMm0=3 build measured 1.181 GB .bss per rank (~9.4 GB on 8 ranks, container has 9 GB). Estimate at MMm0=1 is ~0.84 GB per rank (~6.7 GB); not measured yet.
- `.gitignore` in each sim folder tracks only jobcomp, cppdefs.h, param.h, croco.in (+ prepro/*.py for amchitka).

Next: the user profiles `sims/kh_inst/` (upstream KH_INST copy, serial, 128x1x128, 1600 steps) using the commands I gave (jobcomp, /usr/bin/time -v or bash time, tail -f croco.log). Then scale to Amchitka. Open items: output settings, nudg_cof inflow tau, rest-state rx1 test, reflection check, Coriolis at MMm0=1.

**Why:** Long multi-session setup; avoids re-deriving decisions.
**How to apply:** Start from this state; ask before running anything ([[ask-before-running]]).
