"""croco_ini.nc for 00b: the area-averaged profile (profile_<month>.csv, column 'all') on every
column's sigma levels, at rest (zeta, ubar, vbar, u, v = 0).

Sigma levels as CROCO computes them (set_scoord.F / set_depth.F, NEW_S_COORD, zeta = 0). The profile
is interpolated linearly in depth; above its first level (0.49 m) and below its deepest level with
data it is held constant. Cells with h <= 0 (flats, dry at rest) get the surface values.
Layout follows a working CROCO initial file (tutorials/coastal/vilaine_ini.nc).

Usage: python make_ini.py [YYYY-MM]  -> croco_ini.nc
"""

import sys
from pathlib import Path

import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
GRID = HERE.parent / "croco_grd.nc"
SIG = {"N": 40, "theta_s": 7.0, "theta_b": 2.0, "hc": 200.0}  # croco.in S-coord
START_DAYS = 44772.0  # 2022-08-01 in days since 1900-01-01 (croco.in start_date / origin_date)


def csf(sc, ts, tb):
    """CROCO set_scoord.F, NEW_S_COORD."""
    c = (1 - np.cosh(ts * sc)) / (np.cosh(ts) - 1)
    return (np.exp(tb * c) - 1) / (1 - np.exp(-tb))


def sigma_r():
    n = SIG["N"]
    sc = (np.arange(1, n + 1) - n - 0.5) / n
    return sc, csf(sc, SIG["theta_s"], SIG["theta_b"])


def sigma_w():
    n = SIG["N"]
    sc = (np.arange(n + 1) - n) / n
    return sc, csf(sc, SIG["theta_s"], SIG["theta_b"])


def read_profile(month: str):
    data = np.genfromtxt(HERE / f"profile_{month}.csv", delimiter=",", names=True)
    ok = np.isfinite(data["temp_all"]) & np.isfinite(data["salt_all"])
    return data["depth_m"][ok], data["temp_all"][ok], data["salt_all"][ok]


def depth_of_levels(h):
    """Depth (positive down) of rho levels (N, ny, nx) at rest; h <= 0 columns get depth 0."""
    sc, cs = sigma_r()
    hc = SIG["hc"]
    hp = np.maximum(h, 1e-3)
    z = hp * (hc * sc[:, None, None] + hp * cs[:, None, None]) / (hc + hp)
    return np.where(h > 0, -z, 0.0)


def write(path, grid_shape, temp, salt):
    ny, nx = grid_shape
    n = SIG["N"]
    with netCDF4.Dataset(path, "w") as nc:
        nc.title = "gulf 00b initial state: area-averaged GLORYS12 profile, at rest"
        for name, size in {
            "xi_rho": nx, "eta_rho": ny, "xi_u": nx - 1, "eta_u": ny, "xi_v": nx,
            "eta_v": ny - 1, "s_rho": n, "s_w": n + 1, "scrum_time": 1,
        }.items():  # fmt: skip
            nc.createDimension(name, size)
        t = nc.createVariable("scrum_time", "f8", ("scrum_time",))
        t.units = "days since 1900-01-01T00:00:00Z"
        t[:] = START_DAYS
        sc_r, cs_r = sigma_r()
        _, cs_w = sigma_w()
        nc.createVariable("sc_r", "f8", ("s_rho",))[:] = sc_r
        nc.createVariable("Cs_r", "f8", ("s_rho",))[:] = cs_r
        nc.createVariable("Cs_w", "f8", ("s_w",))[:] = cs_w
        for name in ("hc", "theta_s", "theta_b"):
            nc.createVariable(name, "f8", ())[:] = SIG[name]
        zeros = {
            "zeta": ("eta_rho", "xi_rho"), "ubar": ("eta_u", "xi_u"),
            "vbar": ("eta_v", "xi_v"), "u": ("s_rho", "eta_u", "xi_u"),
            "v": ("s_rho", "eta_v", "xi_v"),
        }  # fmt: skip
        for name, dims in zeros.items():
            nc.createVariable(name, "f8", ("scrum_time", *dims))[:] = 0.0
        nc.createVariable("temp", "f8", ("scrum_time", "s_rho", "eta_rho", "xi_rho"))[0] = temp
        nc.createVariable("salt", "f8", ("scrum_time", "s_rho", "eta_rho", "xi_rho"))[0] = salt


def main() -> None:
    month = sys.argv[1] if len(sys.argv) > 1 else "2022-08"
    zp, tp, sp = read_profile(month)
    with netCDF4.Dataset(GRID) as g:
        h = np.asarray(g["h"][:])
    depth = depth_of_levels(h)
    temp = np.interp(depth, zp, tp)  # np.interp holds the end values outside the profile
    salt = np.interp(depth, zp, sp)
    write(HERE / "croco_ini.nc", h.shape, temp, salt)
    print(
        f"profile {month}: {len(zp)} levels, 0 to {zp[-1]:.0f} m (held constant below); "
        f"grid max depth {h.max():.0f} m"
    )
    print(f"temp {temp.min():.2f} to {temp.max():.2f} C, salt {salt.min():.3f} to {salt.max():.3f}")
    print(f"wrote {HERE / 'croco_ini.nc'}")


if __name__ == "__main__":
    main()
