# Amchitka incremental — notes

## To learn

- **Courant number.** What it is, and why it limits the time step. Came up when planning to deepen
  KH_INST from 256 m to 1100 m: the fast (barotropic) step has to follow surface waves moving at
  sqrt(g*h), so with `NDTFAST` = 20 the extra depth would take CROCO's `Cu_max` from 0.53 to 1.10.
  `NDTFAST` = 42 brings it back to about 0.52.
  Where CROCO computes it: `setup_grid2.F`; where it prints it: near the top of `croco.log`.

## Timings

KH_INST, 128 cells in x, dx = dz = 2 m, 3200 steps of 0.3 s, serial, `real` time of `./croco` (one run
each, includes writing 161 history records). `NDTFAST` was raised with depth to hold `Cu_max` near 0.52.

| Depth (m) | N | NDTFAST | Cu_max | Time (s) |
|---|---|---|---|---|
| 256 | 128 | 20 | 0.532 | 34.5 |
| 384 | 192 | 25 | 0.521 | 61.6 |
| 512 | 256 | 29 | 0.518 | 99.3 |
