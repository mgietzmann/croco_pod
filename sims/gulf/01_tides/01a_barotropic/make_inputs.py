"""Initial and boundary files for gulf 01a: uniform T/S at rest (as 00a: 20 C, 35), clock in days
since 1900-01-01 so the model time matches the tide file's origin.

- croco_ini.nc: 00b's make_ini.py writer (imported, not copied) with uniform T and S.
- croco_bry.nc: zeta = ubar = vbar = 0 and uniform T/S on the west, south and east edges, at two
  times bracketing the run. CROCO adds the tide to these boundary values (clm_tides.F, Z_FRC_BRY /
  M2_FRC_BRY), so the tide is the only thing that comes in. Layout as croco_pytools' crocoibc.py.

Usage: python make_inputs.py  -> croco_ini.nc, croco_bry.nc
"""

import sys
from pathlib import Path

import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "00_grid_rest" / "00b_stratified"))
import make_ini as m00b  # noqa: E402  (00b's sigma levels and initial-file writer)

GRID = HERE.parents[1] / "00_grid_rest" / "croco_grd.nc"
TEMP, SALT = 20.0, 35.0  # 00a's ANA_INITIAL values
BRY_DAYS = (44771.0, 44806.0)  # 2022-07-31 and 2022-09-04, days since 1900-01-01 (run 08-01 to 09-02)
EDGES = {  # edge: dimension along it for rho, u and v points (crocoibc.py)
    "west": ("eta_rho", "eta_rho", "eta_v"),
    "east": ("eta_rho", "eta_rho", "eta_v"),
    "south": ("xi_rho", "xi_u", "xi_rho"),
}


def write_bry(path, grid_shape):
    ny, nx = grid_shape
    n = m00b.SIG["N"]
    with netCDF4.Dataset(path, "w") as nc:
        nc.title = "gulf 01a boundary: at rest, uniform T/S (tides are added by CROCO)"
        for name, size in {
            "xi_rho": nx, "eta_rho": ny, "xi_u": nx - 1, "eta_v": ny - 1,
            "s_rho": n, "bry_time": len(BRY_DAYS),
        }.items():  # fmt: skip
            nc.createDimension(name, size)
        t = nc.createVariable("bry_time", "f8", ("bry_time",))
        t.units = "days since 1900-01-01T00:00:00Z"
        t[:] = BRY_DAYS
        for edge, (rho, u, v) in EDGES.items():
            nc.createVariable(f"zeta_{edge}", "f8", ("bry_time", rho))[:] = 0.0
            nc.createVariable(f"ubar_{edge}", "f8", ("bry_time", u))[:] = 0.0
            nc.createVariable(f"vbar_{edge}", "f8", ("bry_time", v))[:] = 0.0
            nc.createVariable(f"temp_{edge}", "f8", ("bry_time", "s_rho", rho))[:] = TEMP
            nc.createVariable(f"salt_{edge}", "f8", ("bry_time", "s_rho", rho))[:] = SALT


def main() -> None:
    with netCDF4.Dataset(GRID) as g:
        h = np.asarray(g["h"][:])
    shape3 = (m00b.SIG["N"], *h.shape)
    m00b.write(HERE / "croco_ini.nc", h.shape, np.full(shape3, TEMP), np.full(shape3, SALT))
    with netCDF4.Dataset(HERE / "croco_ini.nc", "a") as nc:
        nc.title = "gulf 01a initial state: uniform T/S (20 C, 35), at rest"
    write_bry(HERE / "croco_bry.nc", h.shape)
    print(f"wrote croco_ini.nc (T {TEMP}, S {SALT}, at rest) and croco_bry.nc (at rest)")


if __name__ == "__main__":
    main()
