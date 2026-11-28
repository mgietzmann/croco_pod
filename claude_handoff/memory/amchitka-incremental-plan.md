---
name: amchitka-incremental-plan
description: "START HERE for Amchitka - where sims/amchitka_incremental stands (2026-11-24), what is proven, next steps, the todo list against the paper"
metadata:
  node_type: memory
  type: project
  originSessionId: f999ec90-8071-4f02-95af-26c4d316bc4e
  modified: 2026-11-28T23:43:04.686Z
---

**CURRENT STATE 2026-11-28 (read this first; older blocks below are history):**
- Real sill with K1 tide works for half a K1 cycle: `sims/sill_k1_day` (960 x 550, dx 20 m, dz 2 m, 1100 m deep,
  ridge 274 m at x 8.3 km, f = 0, v = 0, edges u = 0.137 sin(7.292e-5 t), NBQ_PRECISE, dt 0.3, NDTFAST 10, 4 ranks,
  144000 steps = 43200 s, history every 60 s = 22 GB). MAIN: DONE, no NaN, 25.2 h on the M1. Config is in git
  (run_day.sh and make_blowup_movie.py are not: .gitignore excludes them).
- Results: lee-side downslope jet (max |u| 1.46 m/s), hydraulic-jump-like churning from ~10.5 km, overturning eddies
  100-300 m (5-15 cells, partly grid-limited; no turbulence closure) up to near the surface, still there at slack
  (33,000 inverted cells). 2dx share of w 0.15-0.25 (x), 0.00-0.02 (z), not growing. Movies day_w.mp4,
  day_density_full.mp4 (not in git).
- OPEN: a surface-heavy current 0.2-0.5 m/s across the whole 19 km box, return flow below ~500 m, persists at slack.
  Candidates: blocking of deep water below the ridge top (physical in 2D) or internal waves trapped by the edges
  (OBC_TSPECIFIED pins density; no OBC_M3 condition). Offered a read-only check; not done.
- Offered, not done: Thorpe estimate on the lee side; rotation; full K1 cycle; 10 m x 1 m.
- Restarts are not seamless (no w in the restart file). Fresh starts preferred by the user.

Goal: build up to Abe & Nakamura (2013) exp 11 (K1 lee waves over the Amchitka sill) one change at a time in
`sims/amchitka_incremental`, starting from stock KH_INST. User wants to understand each step. Detailed findings are
in that folder's `Notes.md` (read it first); this is the index.

**UPDATE 2026-11-25 (supersedes the State and Next parts below where they differ):** HEAD is 58592ce (4400 m box, not
pushed). Edge drift was mostly the box being too small (see the folder's Notes.md); the open-edge question is closed for
now. Uncommitted in the main folder: real sill (960 columns, 20 m, 19.2 km, ridge at x = 8.32 km, `topo_fig2.csv`) and,
in make_inputs.py, K1 edge forcing u = 0.137 sin(7.292e-5 t). Two 10 min serial runs on it, both MAIN: DONE: still
(`*_sill_still`, 24m11s, rest error 3e-4 m/s growing) and K1 (`khinst_his.nc`, 26m32s, max |u| 0.024, clean). At 600 s the
tide is only 4% of its peak, so K1 surviving proves the start only. Next: the user wanted to return to the K1 run
at sleep; serial cost is about 26 min per 10 min simulated, so 6 h to peak flow is about 16 h. BRY_END is 4000 s in
make_inputs.py and has to grow. Timed 2026-11-25: 4 ranks 1.2x serial (same answer to output precision).
`sims/sill_k1_night` is ready for the user to start (`./run_night.sh`, 46000 steps, 3.8 h of ocean, about 8 h wall). Restarts are
not seamless (no w in the restart file; EXACT_RESTART would not add it): jolt measured in sims/sill_k1_rsttest.

**State (2026-11-24, HEAD "sticky bump, slick flats", local branch amchitka-incremental, NOT pushed, clean):**
- Grid/ini/bry come from `make_inputs.py` (ANA_GRID/ANA_INITIAL off); KH_INST key; PGF_FLAT_BOTTOM undef'd after the
  cppdefs_dev.h include; 55 x 1 x 550 cells, 20 m x 2 m, 1100 x 1100 m; 100 m Gaussian bump (toy sill).
- Paper's density (sigma-theta carried as `temp`, lin_EOS 0 0 0 -1 0), DU = 0 (no planted shear).
- Open W/E edges fed by croco_bry.nc: OBC_M2SPECIFIED + OBC_TSPECIFIED; EDGE_U = 0.10 m/s, half-cosine ramp 600 s.
- NBQ_PRECISE, CSOUND_NBQ 520, NDTFAST 10, VISC2_NBQ 100, dt 0.3 s, 6000 steps = 30 min (about 3.6 min serial alone).
- Drag (Zob 1 mm, Cdb_max 0.1), exp 11 viscosity (UV_VIS2, TS_DIF2), Z0B_VAR sticky bump / slick flats.
- No rotation, no sponge, y sides are closed walls. NWRT 20.
- The output in sims/amchitka_incremental (khinst_his.nc) is from an older config (moving, pre-drag). The matching
  output for HEAD is in sims/drag_c_tspec (and drag_b_tspec without the split).

**Proven / understood**
- NBQ_PERF (default) gets w wrong on slopes (w ~ omega); PRECISE is right. Cause unknown.
- Open edges with OBC_M2CHARACT at rest ring up an acoustic organ-pipe mode (period 4*depth/c) that the edge feeds;
  OBC_M2SPECIFIED stops it. Predicted and matched at c = 520 (8 s).
- With horizontal diffusion OBC_TORLANSKI makes a garbage ghost density at the west edge; OBC_TSPECIFIED fixes it.
- MPI: same answer, but slower for this 55-column box at 2-4 ranks. User: size goes last, physics first.
- MOVING_START (hotstart: interior and edges already at EDGE_U) equals the ramped run 300 s early; switch exists only in
  sims/amchitka_inc_start010/make_inputs.py, not committed.
- Hour run (12000 steps): flow outgrows the box by about 2000 s (jump near the east edge; edge u profile drifts).

**Next, decided by user 2026-11-25:** (1) leave rotation out for now (f = 0, v = 0; user expects to learn plenty without
it). (2) Find an open-boundary condition that does not drift. Evidence: in the hour run (sims/amchitka_inc_hour, 3600 s)
the depth-average was pinned at 0.100 but the bottom cell at the edges fell from 0.085 to 0.049 (W) and 0.087 to 0.037 (E)
between 600 and 3600 s; u and w edges still use OBC_M3ORLANSKI / OBC_WORLANSKI / OBC_NBQORLANSKI with weak nudging
(nudg_cof 1 / 180 days), the same kind of rule that made a garbage ghost density (TORLANSKI). First bite I proposed: look
at the u and w ghost/edge cells in runs that already exist (amchitka_inc_hour, drag_c_tspec; note the hour run is
pre-drag), then read u3dbc.F, wnbq_bc.F, unbq_bc.F. Candidates not tried: OBC_M3SPECIFIED, stronger nudging, OBC_TUPWIND,
OBC_WSPECIFIED / OBC_NBQSPECIFIED, sponge. Drift may be partly real (upstream blocking, lee wave reaching the edge), so
separate that from a bad rule before switching keys.
Rotation, when it comes: NS_PERIODIC instead of closed y walls, UV_COR, f = 1.16e-4, v = (f/sigma) U at start and edges
(sims/amchitka/prepro/tide_k1.py). Effect on depth-varying u is about (f t)^2/2: 2% at 30 min, 9% at 1 h, 79% at 3 h, so
it is needed before long runs. v also raises quadratic drag on u.

**Still missing against the paper:** rotation; K1 sine instead of a ramp to 0.10 m/s (peak 0.55 m/s at the ridge top,
0.137 on the flats, about 6 h to peak, natural slow ramp); real double-ridge sill (up to 274 m, rx1 13.6, use MIX_GEO
question); wider box; sponges / stretched edges (default SPONGE made things worse); 10 m x 1 m; first half K1 cycle
(12 h). Open ideas: check that u and w edge radiation rules don't have the TORLANSKI problem; UV_MIX_GEO/TS_MIX_GEO
(never approved by user); VISC2_NBQ sensitivity; crest-u creep; does VISC2 matter.

**Why:** Yesterday's all-at-once 20 m run (`sims/amchitka_20m`) blew up at step 53 / 106 s at the edges, cause still open.
The organ pipe is not fast enough to explain that.
**How to apply:** one change per step; keep ~3 sims side by side in sibling folders (untracked), fold back only what
works; main folder must match, byte for byte, the run that passed before committing. See [[ask-before-running]] and
[[working-style-amchitka]].

2026-11-26 03:03 UTC: user started (via Claude) the night K1 run in sims/sill_k1_night: 4 ranks, 46000 steps = 13800 s
ocean, expected about 8 h wall (ends about 11:00 UTC). Output khinst_his.nc (history every 60 s), restarts every 2000 steps,
log croco.log. Purpose: de-risk whether long K1 runs blow up. Next: check MAIN: DONE / NaN, max |u|, inversions.

2026-11-26: night run finished (MAIN: DONE, 7h51m, no NaN; lee-side jet and churning patch from ~10,500 s, max |w| 0.40,
2dx share of w steady 0.13-0.15; movies night_w.mp4, night_density.mp4). User chose a fresh day run over a restart (restart
jolt): sims/sill_k1_day, same binary/inputs, BRY_END 44400, NTIMES 144000 = 43,200 s (half K1 cycle, just past slack), history
every 60 s (~23 GB). 200-step smoke bit-identical to the night smoke. Started 2026-11-26 16:05 UTC, expected ~24.6 h
(ends ~16:40 UTC 2026-11-27). Next: check MAIN: DONE/NaN, peak flood (21,540 s) and slack behaviour, movies.

2026-11-27: sims/sill_k1_day finished 17:17 UTC (MAIN: DONE, no NaN, 25.2 h wall, history 22 GB). Lee-side overturning
eddies 100-300 m from about peak flood, still there at slack. Open question: surface-intensified 0.2-0.5 m/s current across
the whole box that persists at slack (blocking below the ridge top, or edges trapping internal waves?). Details in
building_intuition/Context.md log. User pushed the day-run config themselves. Disk: diag_*/drag_* .nc deleted 2026-11-26;
~17 GB free after the run (something on the Mac side used ~130 GB since 11-25).
