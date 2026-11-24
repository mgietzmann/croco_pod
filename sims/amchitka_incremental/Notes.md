# Amchitka incremental — notes

## To learn

- **Courant number.** What it is, and why it limits the time step. Came up when planning to deepen
  KH_INST from 256 m to 1100 m: the fast (barotropic) step has to follow surface waves moving at
  sqrt(g*h), so with `NDTFAST` = 20 the extra depth would take CROCO's `Cu_max` from 0.53 to 1.10.
  `NDTFAST` = 42 brings it back to about 0.52.
  Where CROCO computes it: `setup_grid2.F`; where it prints it: near the top of `croco.log`.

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
- The KH_INST key turns on `PGF_FLAT_BOTTOM`; it has to go before adding a sill.
- `CSOUND_NBQ` = 10 m/s is far below the guideline in `initial_nbq.F` (5 * sqrt(g*h), about 520 m/s at
  1100 m). All of these runs finished anyway, so the guideline alone does not explain the amchitka_20m
  blow-up. Not tested with a tide or open edges.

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
