# Amchitka incremental — notes

## To learn

- **Courant number.** What it is, and why it limits the time step. Came up when planning to deepen
  KH_INST from 256 m to 1100 m: the fast (barotropic) step has to follow surface waves moving at
  sqrt(g*h), so with `NDTFAST` = 20 the extra depth would take CROCO's `Cu_max` from 0.53 to 1.10.
  `NDTFAST` = 42 brings it back to about 0.52.
  Where CROCO computes it: `setup_grid2.F`; where it prints it: near the top of `croco.log`.

- **Why the speed of sound matters so much.** NBQ replaces real sound (about 1500 m/s) with a slower
  pseudo-acoustic wave, `CSOUND_NBQ`, that carries the nonhydrostatic pressure. Things to understand:
  what it has to be faster than (the flow, internal waves, surface waves), why too slow goes unstable
  rather than just inaccurate, and what too fast costs (it has to fit in a fast step: c * dtfast / dx).
  Seen here: with c = 10 m/s the vertical velocity over the bump climbed at about 10 m/s, and with
  NBQ_PRECISE the surface grew exponentially and the run blew up; c = 200 m/s ran through. CROCO's
  guideline is about 5 * sqrt(g*h) (`initial_nbq.F`), about 520 m/s at 1100 m. sqrt(g*h) is the speed of
  long waves only: in 1100 m of water a 1100 m wave travels at about 41 m/s (deep-water theory).

- **Open boundary conditions in general.** We have hit trouble at the open edges in several ways, so it is worth
  learning properly what each rule does and which ones suit NBQ with strong stratification. Each quantity
  has its own rule and its own key (defaults in brackets, from `cppdefs_dev.h`):
  depth-average flow `OBC_M2SPECIFIED` / `OBC_M2CHARACT` (default) / `OBC_M2ORLANSKI`; flow at each depth
  `OBC_M3SPECIFIED` / `OBC_M3ORLANSKI` (default); tracers `OBC_TSPECIFIED` / `OBC_TORLANSKI` (default) /
  `OBC_TUPWIND`; surface height `zetabc.F`; NBQ's own `OBC_NBQORLANSKI`, `OBC_WORLANSKI`, `NBQ_NUDGING`,
  `NBQCLIMATOLOGY`, `NBQ_FRC_BRY`; plus `SPONGE` and the nudging times in `nudg_cof`. The rules are in
  `u2dbc.F`, `u3dbc.F`, `t3dbc.F` and `zetabc.F`.
  Things to understand: what each rule assumes about how waves leave; what a "radiation" (Orlanski) rule
  does when the gradients at the edge are nearly zero; what the `SPECIFIED` rules reflect back; how the
  paper's choice (starting density imposed at inflow, outflow condition at outflow, sponges) maps onto
  these. Seen so far (details in "Open edges" below):
  - `OBC_M2CHARACT` fed an acoustic ringing of the whole column; `OBC_M2SPECIFIED` stopped it.
  - `SPONGE` with CROCO's default settings made the still case blow up sooner, not later.
  - With drag, viscosity and horizontal diffusion on, `OBC_TORLANSKI` produced a ghost-cell density 1.7 kg/m3
    off at the west edge within 18 s; horizontal diffusion then carried it into the box. The cause inside the
    rule is not known. Without diffusion the same rule stayed at the starting value. `OBC_TSPECIFIED` fixes
    it (see "Drag and viscosity").
  - In the 0.10 m/s hour-long run the flow at each depth drifted at the edges (bottom cell 0.085 to 0.049
    west, 0.087 to 0.037 east, 600 to 3600 s) although the depth average was pinned.

## What we've learned about scale

Flow is u = -U tanh((z - z0)/h), U = 1 m/s, seeded with a 1% wave in u. Evidence is from our runs unless
marked as theory or guess.

**Cost**

- Cost follows cells x fast steps. At dx = 2 m it was 0.031-0.033 us per cell per fast step at 256, 384
  and 512 m depth.
- Fast steps are set by surface waves, c = sqrt(g*h), crossing a cell: more depth or smaller dx needs more.
  Deeper therefore costs twice (more levels, more fast steps): time went like depth^1.5.
- NBQ makes each fast step a 3D sweep, which is why they dominate the bill. (Read from the source.)
- dx counts twice as well, until few fast steps are left: 2 -> 4 m was 3.1x cheaper, but at 20 m
  (NDTFAST 3) a fast step cost 0.13 us per cell. Guess: the slow step dominates by then.
- dz does not affect the fast step; it only adds cells. Width costs in proportion (1.72x cells, 1.78x time).

**Resolution**

- Cells per wavelength decide whether billows grow. 128 m waves (512 m depth, seeded alike): 64 cells
  (dx 2 m) and 32 cells (dx 4 m) grew at 0.0092 and 0.0091 1/s; 6.4 cells (dx 20 m) grew at about 0.004
  and had not rolled up by 960 s. At dx = 20 m, 550 m (27.5 cells) and 640 m (32 cells) waves do roll up.
  The 20 m test also had only 3 fast steps, not tested separately.
- Spiral arms thin to 1-2 cells. From there mixing is numerical (WENO5), and 2D has no 3D breakdown.
  Trust the roll-up more than the mixing.
- In the 512 m deep, dx = 20 m run temperature left its starting range from 1800 s, by up to 0.0135 C
  (8% of the range). The finer runs stayed inside, and so did both 1100 m runs up to 1800 s. Not explained.

**Billow size**

- Wavelength scales with shear thickness: fastest growth near 14 h; waves shorter than about 6.3 h do not
  grow. (Theory.) So h and the seed wavelength have to change together.
- Box width and seed decide which waves can appear. Two identical waves cannot pair.
- Growth time scales with h/U, so thicker layers need longer runs. (Theory.)
- Ri = N^2/S^2 decides whether they grow. Thickening the shear 4x (h 10 -> 40 m, density unchanged) took
  mid-layer Ri from 0.117 to 1.86 and nothing grew in 960 s. Cutting the density jump (drho 1.2 -> 0.075)
  brought it back to 0.116 and it rolled up. Ri must be above 0.25 everywhere to rule growth out: with a
  density layer thinner than the shear, the minimum can be off-centre (0.053 in the run that stayed flat).
- A nearby boundary probably limits height. With a 640 m wave, a layer at 128 m depth (512 m deep) was
  204 m thick at 1800 s, and one at 550 m (1100 m deep) was 292 m; the second also had symmetric +-1 m/s
  flow and more fast steps. In the two 1100 m deep runs thickness / wavelength was 0.46 at 1800 s.

**Setup details that matter**

- `get_initial.F` reads no w, so only the u seed survives. Billows start about 2 minutes later (256 m case).
- With the layer off mid-depth, removing the depth mean gives the layers unequal speeds and the billows
  drift.
- The KH_INST key turns on `PGF_FLAT_BOTTOM`. It is undefined in `cppdefs.h` after the `cppdefs_dev.h`
  include; on a flat bottom this changed w and sigma-theta by no more than 1e-5.
- `CSOUND_NBQ` = 10 m/s is far below the guideline in `initial_nbq.F`. All flat-bottom runs finished
  with it anyway (NBQ_PERF). See "Open edges" below for what happens with open edges.

## Slopes: NBQ_PRECISE and the sound speed

Test case: 100 m Gaussian bump (sigma 150 m, max slope 0.4) in the 1100 m box, paper's density profile,
+-1 m/s shear, NDTFAST 5. The floor is the NBQ default (NBQ_FREESLIP off: w = 0 at the floor), kept on
purpose.

- **At rest** (NBQ_PERF) the bump is quiet: max |u| 6.9e-7 m/s after 1800 s, about what the 1e-6 m2/s
  vertical diffusivity should drive up the slope (estimate 7.1e-7). rx1 = 4.3 here, 13.6 in amchitka_20m.
- **NBQ_PERF (the default) gets w wrong on a slope.** w should equal omega + u * (slope of the level).
  With PERF it came out close to omega alone, off by up to 0.45-0.48 m/s; with PRECISE it agrees to 0.03
  m/s or better. Same sound speed (10 m/s), so this is PERF, not the sound speed. PERF conserved volume
  and total density content (to about 1e-13 and 1e-10), so it is not a mass problem. Cause not found in the
  source (suspect: the slope terms that NBQ_GRID_SLOW stores and refreshes once per slow step). Flat runs
  cannot show it, because w = omega there. amchitka and amchitka_20m use PERF on a slope: not checked.
- **NBQ_PRECISE needs a sensible sound speed.** c = 10 m/s blew up at step 278 (83 s): the free surface
  grew from about 0.002 m at 24 s to 17 m. c = 200 m/s finished 6000 steps, all else equal. Only these
  two values tried, at NDTFAST 5. Not known how low it can go.
- **Cost:** PRECISE took about 25 ms per step against 14.5 for PERF, about 1.7x (152 s for 6000 steps).
  The sound speed costs nothing by itself unless it forces more fast steps.
- The bump flow is a slap-and-release start with periodic sides, so do not read physics into it.

## Timings

KH_INST, width = dx * LLm0, dz = 2 m, dy = dx, 0.3 s steps, 3200 of them unless noted, serial, `real`
time of `./croco` (one run each, including history output: 161 records, 76 for the 6000-step runs).
`NDTFAST` was chosen to hold `Cu_max` near 0.5. The 512 m, dx = 20 m case also ran for 12800 steps (with
drho = 0.075, 161 records): 35.3 s.

| Depth (m) | N | dx (m) | LLm0 | NDTFAST | Cu_max | Time (s) |
|---|---|---|---|---|---|---|
| 256 | 128 | 2 | 128 | 20 | 0.532 | 34.5 |
| 384 | 192 | 2 | 128 | 25 | 0.521 | 61.6 |
| 512 | 256 | 2 | 128 | 29 | 0.518 | 99.3 |
| 512 | 256 | 4 | 64 | 15 | 0.501 | 32.0 |
| 512 | 256 | 20 | 32 | 3 | 0.501 | 10.2 |
| 1100 | 550 | 20 | 32 | 5 | 0.441 | 47.6 (6000 steps) |
| 1100 | 550 | 20 | 55 | 5 | 0.441 | 84.8 (6000 steps) |

## Open edges: OBC_M2SPECIFIED

Setup: bump at rest, NBQ_PRECISE, west and east open, boundary file (`croco_bry.nc`) with still water and
the paper's density profile, no sponge. The default for the depth-average flow is `OBC_M2CHARACT`.

- **OBC_M2CHARACT blew up at rest** (c = 200, NDTFAST 5: step 2150, 645 s). With `SPONGE` it died sooner
  (step 898). **OBC_M2SPECIFIED finished** 6000 steps and matches the closed (periodic) still run:
  max |u| 6.5e-7, max |w| 1.2e-7 m/s at 1800 s.
- **What goes wrong.** NBQ water is compressible, so the column rings like an organ pipe: fixed at the
  floor, free at the surface, period 4 * depth / CSOUND_NBQ. OBC_M2CHARACT lets water out when the surface
  is high. In this mode the surface is high because the column is stretched, when its pressure is low, so
  the edge pulls water out just when that adds energy. The mode grows from roundoff.
- **Evidence.**
  - c = 200: period 19.8 s (20.0-22.0 s expected), w zero at the floor and largest near the surface,
    growth 0.042 1/s.
  - Pressure (from saved u, w and zeta) is opposite in sign to the surface height (correlation -0.96), and
    the work done by the edges is about 0.9 of the energy growth (correlation 0.997). Estimated, since
    pressure is not saved.
  - Predicted before running, c = 520 and NDTFAST 10: period 8 s and continued growth of 0.04-0.08 1/s.
    Got 7.95 s and 0.053, and it blew up at step 1913. A faster sound speed is not a cure here.
  - Twice the width (2200 m): growth about half or less (0.015-0.021 against 0.042; fit near the noise).
    A simple estimate, 8 * sqrt(g*H) / (pi^2 * L), gives 0.076 for 1100 m (0.042 measured) and would put a
    14 km box at about 0.003 1/s. Not run.
- **With a moving edge** (c = 520, NDTFAST 10, OBC_M2SPECIFIED): u ramped from 0 to 0.01 m/s over 600 s ran
  6000 steps. The edges hold 0.0100 m/s, the crest has 0.0110 (= 1100/1000), and the surface tilt while
  accelerating matches du/dt * width / g. u at the crest floor crept from 0.016 to 0.023 m/s from 600 to
  1800 s; not explained.
- **At 0.10 m/s** (same setup, EDGE_U = 0.10): 6000 steps, no ringing (mean-surface wobble 3.1e-6 m after
  700 s, 2.6e-6 m later). Edges 0.100, crest 0.110 m/s, surface tilt 15 mm per side at 300 s. Crest-floor u
  (bottom cell, just east of the crest) peaks at about 0.175 m/s near 1500 s and does not level off: it is
  0.174 at 1800 s and, in the hour-long run, 0.148 at 3600 s, while the fastest bottom flow moves down the
  lee slope. A lee wave starts above the bump, its bands leaning upstream with height
  (from the picture; wavelength not measured). Density changes by at most 0.014 kg/m3. A fast ramp has not
  been tried.
- **Limits.** A pinned depth-average flow does not let surface waves leave. This is what the paper does
  (rigid lid, same flow at both edges). The CROCO guide recommends OBC_M2CHARACT for tides; our case is
  NBQ in a small, deep box. This does not explain the amchitka_20m blow-up at 106 s, which was too fast.
- **Sound speed and fast steps.** The guide wants CSOUND_NBQ >= 5 * sqrt(g*H) (519 m/s) and NBQ_HADV < 1.7.
  At c = 520, dx = 20 m: NDTFAST 7 (NBQ_HADV 1.58) died at slow step 4 on a 2-cell zig-zag next to the edge;
  8 (1.38) and above survived 200 steps. `DIAG_CFL` (in cppdefs.h, not committed) prints these numbers.

## Drag and viscosity

Moving case (0.10 m/s, bump, 1800 s), one thing added at a time. Baseline has no drag and no viscosity: u at
the crest floor is 0.174 m/s at 1800 s, and w = 0 at the floor (NBQ_FREESLIP off) while u slides.

- **Drag only** (`bottom_drag` Zob = 1e-3 m, Cdb_max 0.1; Cdb_max = 0 would switch it off): crest floor u
  0.150 m/s, next cell up unchanged (0.173), lee side bottom cell 0.162 to 0.102. With 1e-6 m2/s vertical
  viscosity the drag cannot reach past the bottom cell.
- **Drag + viscosity** (paper's exp 11: 0.05 m2/s sideways, 5e-3 vertical; diffusivity 0.01 and 1e-3, i.e.
  viscosity / 5): needs `UV_VIS2` and `TS_DIF2` (without them CROCO ignores `lateral_visc` and
  `tracer_diff2`). A boundary layer forms, about 5 m over the crest and 10 m on the lee side (read off a plot).
- **`OBC_TSPECIFIED` is needed with horizontal diffusion.** With the default `OBC_TORLANSKI` the same setup went
  wrong: ghost-cell density 1.7 kg/m3 off at 18 s, sigma-theta down to 24.6 (start 26.23-27.41), reversed
  flow. With density pinned to the boundary file it stays in range and runs cleanly. Not known why the
  radiation rule fails. u still uses radiation rules at the edges, and so does w in
  the slow step; w in the fast step is zero-gradient (`wnbq_bc.F` undefines its radiation option). They have
  not been checked the same way. A pinned density cannot let water carry its density out, so it will fight the lee wave if it reaches an
  edge.
- **Open choices.** Horizontal mixing is along the model's sloped levels (CROCO default); on a 0.4 slope that
  leaks some density vertically (about 0.01 * slope^2 = 0.0016 m2/s, as big as the vertical diffusivity).
  `UV_MIX_GEO` / `TS_MIX_GEO` would avoid it; not tried. `VISC2_NBQ` is a different (bulk) viscosity, left at 100.
