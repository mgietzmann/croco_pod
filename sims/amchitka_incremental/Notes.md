# Amchitka incremental — notes

## To learn

- **Courant number.** What it is, and why it limits the time step. Came up when planning to deepen
  KH_INST from 256 m to 1100 m: the fast (barotropic) step has to follow surface waves moving at
  sqrt(g*h), so with `NDTFAST` = 20 the extra depth would take CROCO's `Cu_max` from 0.53 to 1.10.
  `NDTFAST` = 42 brings it back to about 0.52.
  Where CROCO computes it: `setup_grid2.F`; where it prints it: near the top of `croco.log`.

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
