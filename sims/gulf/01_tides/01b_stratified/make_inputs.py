"""Boundary file for gulf 01b: at rest, with 00b's stratified profile on the open edges.

The initial state is 00b's croco_ini.nc (symlinked: the GLORYS 2022-08 area-mean profile at rest,
scrum_time 2022-08-01 in days since 1900). The boundary carries the same profile, computed with 00b's
functions (imported, not copied), on the west, south and east edges, with zeta = ubar = vbar = 0 at two
times bracketing the run. CROCO adds the tide to these values. Layout as 01a's croco_bry.nc.

Usage: python make_inputs.py  -> croco_bry.nc
"""

import sys
from pathlib import Path

import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "00_grid_rest" / "00b_stratified"))
import make_ini as m00b  # noqa: E402  (00b's profile, sigma levels and depth functions)

GRID = HERE.parents[1] / "00_grid_rest" / "croco_grd.nc"
MONTH = "2022-08"
BRY_DAYS = (44771.0, 44806.0)  # 2022-07-31 and 2022-09-04, days since 1900-01-01
EDGES = {  # edge: (dimension along it for rho, u, v points; how to take it from a (N, ny, nx) field)
    "west": (("eta_rho", "eta_rho", "eta_v"), np.s_[:, :, 0]),
    "east": (("eta_rho", "eta_rho", "eta_v"), np.s_[:, :, -1]),
    "south": (("xi_rho", "xi_u", "xi_rho"), np.s_[:, 0, :]),
}


def main() -> None:
    with netCDF4.Dataset(GRID) as g:
        h = np.asarray(g["h"][:])
    zp, tp, sp = m00b.read_profile(MONTH)
    depth = m00b.depth_of_levels(h)
    temp, salt = np.interp(depth, zp, tp), np.interp(depth, zp, sp)  # as 00b's make_ini.py
    ny, nx = h.shape
    n = m00b.SIG["N"]
    with netCDF4.Dataset(HERE / "croco_bry.nc", "w") as nc:
        nc.title = f"gulf 01b boundary: at rest, 00b profile ({MONTH}); tides are added by CROCO"
        for name, size in {
            "xi_rho": nx, "eta_rho": ny, "xi_u": nx - 1, "eta_v": ny - 1,
            "s_rho": n, "bry_time": len(BRY_DAYS),
        }.items():  # fmt: skip
            nc.createDimension(name, size)
        t = nc.createVariable("bry_time", "f8", ("bry_time",))
        t.units = "days since 1900-01-01T00:00:00Z"
        t[:] = BRY_DAYS
        for edge, ((rho, u, v), take) in EDGES.items():
            nc.createVariable(f"zeta_{edge}", "f8", ("bry_time", rho))[:] = 0.0
            nc.createVariable(f"ubar_{edge}", "f8", ("bry_time", u))[:] = 0.0
            nc.createVariable(f"vbar_{edge}", "f8", ("bry_time", v))[:] = 0.0
            for name, field in (("temp", temp), ("salt", salt)):
                var = nc.createVariable(f"{name}_{edge}", "f8", ("bry_time", "s_rho", rho))
                var[:] = np.broadcast_to(field[take], (len(BRY_DAYS), *field[take].shape))
    print(f"wrote croco_bry.nc: temp {temp.min():.2f}-{temp.max():.2f} C, salt {salt.min():.3f}-{salt.max():.3f}")


if __name__ == "__main__":
    main()
