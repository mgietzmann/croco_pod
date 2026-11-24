# Amchitka incremental — notes

## To learn

- **Courant number.** What it is, and why it limits the time step. Came up when planning to deepen
  KH_INST from 256 m to 1100 m: the fast (barotropic) step has to follow surface waves moving at
  sqrt(g*h), so with `NDTFAST` = 20 the extra depth would take CROCO's `Cu_max` from 0.53 to 1.10.
  `NDTFAST` = 42 brings it back to about 0.52.
  Where CROCO computes it: `setup_grid2.F`; where it prints it: near the top of `croco.log`.
