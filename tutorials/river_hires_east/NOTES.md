# RIVER hires, east buffer back

Same as `tutorials/river_hires` with one change: the box runs to the stock east wall, x = 5..40 km of the
stock box (`param.h` RIVER `LLm0=70`, was 60; Length_XI = 35 km). Depth formula unchanged (cff = x/40), so
the east end is the stock 150 m flat. Purpose: check whether cutting the east 5 km caused the river_hires
blow-up (step 104, i=10, j=120).

## Agreed outputs (2026-11-29)

Does it blow up, and where/when. If it runs: the river_hires outputs (surface S, T, rho movies; sections).

## Results

Blew up the same way: `STEP2D: ABNORMAL JOB END / BLOW UP`, VMAX 3105.68 m/s at IMAX JMAX = 10 120,
IINT IEXT = 106 1 (river_hires: same cell, step 105). The east buffer is not the cause. Compile OK, 10 s
wall, process exit 0 (CROCO stops itself).

### Run 2: dt halved (2026-11-29)

`croco.in`: dt 135 s, NTIMES 3200, history every 160 steps (6 h), NRST 3200 (the blown-up output was
overwritten). Reason: max w dt/Hz near the north mouth was 1.82 at step 96 of the dt 270 run (river_short:
0.75); u dt/dx was the same in both (~0.3).
`MAIN: DONE`, 299 s wall, no blow-up.

Outputs: `surface_{salt,temp,rho}.mp4`, `sections_yz.mp4`, `sections_yz_day5.png` (`plot_river_outputs.py`,
sections at i=7 / i=17 = stock x 8.25 / 13.25 km); day-5 vs river_short: `compare_short_surface_day5.png`,
`compare_short_sections_day5.png` (`compare_short_day5.py`).

| day 5 | short (1 km) | hires (500 m) |
|---|---|---|
| surface min S | 27.39 | 27.52 |
| surface min T [C] | 8.80 | 8.82 |
| surface min rho-1000 | 21.20 | 21.29 |
| S max over run | 38.341 | 38.608 |
| cells S > 36.01 | 648 | 2858 |
