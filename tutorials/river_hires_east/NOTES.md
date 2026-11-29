# RIVER, short channels at 500 m

Stock RIVER test case (CROCO v2.1.3) changed to double resolution with short straight channels.

## Setup

- `param.h`: RIVER `LLm0=70, MMm0=160, N=20` (dx = dy = 500 m); `Msrc=4`.
- Box: x = 5..40 km of the stock 40 km box (model x + 5 km = stock x), y = 0..80 km.
- `ana_grid.F` (local copy): depth from real x (`cff = (5 + 0.5 (i - 0.5)) / 40`, the stock profile); land
  for i <= 6 (stock x < 8 km, as stock); a straight channel from each source (i = Isrc..6).
- `croco.in`: dt 135 s, NDTFAST 60, NTIMES 3200 (5 days), history every 160 steps (6 h), NRST 3200.
  4 sources of 100 m3/s on u-faces at i = 3 (stock x = 6 km), rows j = 79, 80 and 119, 120: two 2 km long,
  1 km (2-cell) wide channels at stock y = 39-40 and 59-60 km. T = 5 C, S = 0. 1 km of land behind each
  channel head.
- cppdefs.h: `#define RIVER`, `#undef REGIONAL`; everything else stock.

## Why dt 135 s

At dt 270 s (half the stock 540 s) the run blew up on day 0.33 at the north channel mouth
(`STEP2D: BLOW UP`, i = 10, j = 120). The barotropic Courant number was 0.48 and u dt/dx ~0.3 (as at 1 km),
but the vertical Courant number w dt/Hz near the mouth reached 1.82. Cutting the east 5 km was not the
cause (same blow-up with the east wall restored). See the croco skill, "Lessons learned".

## Results (2026-11-29)

`MAIN: DONE`, 299 s wall, no blow-up; max w dt/Hz 0.80 in the 6-hourly history.
Outputs (`python plot_river_outputs.py`): `surface_{salt,temp,rho}.mp4`, `sections_yz.mp4`,
`sections_yz_day5.png` (along-shore y-z sections, top 8 m, at i = 7 / i = 17 = stock x 8.25 / 13.25 km).

Day 5, open ocean: lowest surface S 27.52, T 8.82 C, rho - 1000 21.29. S max over the run 38.608
(initial 36); 2858 cells with S > 36.01 at day 5.
