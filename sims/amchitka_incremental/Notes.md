# Amchitka incremental — notes

## To learn

- **Courant number.** What it is, and why it limits the time step. Came up when planning to deepen
  KH_INST from 256 m to 1100 m: the fast (barotropic) step has to follow surface waves moving at
  sqrt(g*h), so with `NDTFAST` = 20 the extra depth would take CROCO's `Cu_max` from 0.53 to 1.10.
  `NDTFAST` = 42 brings it back to about 0.52.
  Where CROCO computes it: `setup_grid2.F`; where it prints it: near the top of `croco.log`.

## Timings

KH_INST, 256 m wide (640 m at dx = 20 m), dz = 2 m, dy = dx, 3200 steps of 0.3 s, serial, `real` time
of `./croco` (one run each, includes writing 161 history records). `NDTFAST` was chosen to hold `Cu_max`
near 0.52. The last case run for 12800 steps (3840 s) took 35.3 s.

| Depth (m) | N | dx (m) | LLm0 | NDTFAST | Cu_max | Time (s) |
|---|---|---|---|---|---|---|
| 256 | 128 | 2 | 128 | 20 | 0.532 | 34.5 |
| 384 | 192 | 2 | 128 | 25 | 0.521 | 61.6 |
| 512 | 256 | 2 | 128 | 29 | 0.518 | 99.3 |
| 512 | 256 | 4 | 64 | 15 | 0.501 | 32.0 |
| 512 | 256 | 20 | 32 | 3 | 0.501 | 10.2 |
