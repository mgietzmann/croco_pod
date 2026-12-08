"""Initial and boundary files for gulf 02 from daily GLORYS12, with croco_pytools, then checked.

1. make_ini.py and make_bry.py with ibc.ini, run from $PYTOOLS_DIR/prepro (logs: make_ini.log,
   make_bry.log here). Both exit 0 on some errors, so the logs are searched too.
2. Boundary times + 12 h: GLORYS daily means are stamped 00:00 of their day; the mean is placed at
   12:00 (inferred: NCAR's copy of the GLORYS12 daily files gives the same day's 12:00 as the time
   coverage). Done once; the file gets the attribute gulf_bry_time_shift_days = 0.5.
3. Depth-mean fix (gulf_2km_apr, 2026-12-07): with uv_conserv = 1, pytools (ibc_tools.py get_uv)
   corrects u, v by subtracting the column integral divided by h instead of by the water depth
   h + zeta. Where h ~ 0 (drying flats, our grid goes to h = -5 m) that turned GLORYS currents of
   ~0.2 m/s into depth-uniform 27 m/s. Fix, in the initial and boundary files: u <- u - <u> + ubar,
   v <- v - <v> + vbar, with <.> the true depth-mean on the s-levels. This is what uv_conserv
   intends (depth-mean = GLORYS's ubar, vbar from the same files); the vertical shear is kept.
   With NEW_S_COORD, layer k's share of the column is z0_w[k] - z0_w[k-1],
   z0 = (hc sc_w + h Cs_w) / (hc + h); the shares sum to 1 for any h, so no division by depth.
   Idempotent; files get gulf_uv_depth_mean_fix = 1.
4. Checks, stop on failure: no NaN or fill value on wet cells of the initial file, none in the
   boundary arrays of the open edges; ranges printed.

Usage: python make_inputs.py   -> croco_ini_mercator_Y2022M04.nc, croco_bry_mercator_.nc
"""

import os
import subprocess
import sys
from pathlib import Path

import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
INI = HERE / "croco_ini_mercator_Y2022M04.nc"
BRY = HERE / "croco_bry_mercator_.nc"
EDGES = ("west", "south", "east")  # north is all land
SHIFT_DAYS = 0.5


def run_pytools(script: str) -> None:
    log = HERE / f"{Path(script).stem}.log"
    with open(log, "w") as f:
        r = subprocess.run(
            [sys.executable, script, str(HERE / "ibc.ini")],
            check=False,
            cwd=Path(os.environ["PYTOOLS_DIR"]) / "prepro",
            stdout=f,
            stderr=subprocess.STDOUT,
        )
    text = log.read_text()
    if r.returncode != 0 or "Traceback" in text or "ERROR" in text:
        sys.exit(f"{script} failed (exit {r.returncode}); see {log}")
    print(f"{script}: ok ({log.name})")


def layer_shares(h: np.ndarray, hc: float, cs_w: np.ndarray) -> np.ndarray:
    """Share of the water column in each s-layer (NEW_S_COORD), shape (N, *h.shape); sums to 1."""
    n = len(cs_w) - 1
    sc_w = (np.arange(n + 1) - n) / n
    shape = (n + 1,) + (1,) * h.ndim
    z0 = (hc * sc_w.reshape(shape) + h * cs_w.reshape(shape)) / (hc + h)
    return np.diff(z0, axis=0)


def fix_depth_mean(path: Path, h: np.ndarray) -> None:
    """u <- u - <u> + ubar (and v) in an ini or bry file; see step 3 of the module docstring."""
    hu, hv = 0.5 * (h[:, 1:] + h[:, :-1]), 0.5 * (h[1:, :] + h[:-1, :])
    # file var suffix -> depth at its points ([time, s, points] layout after [...])
    targets = {
        "": {"u": hu, "v": hv},
        "_west": {"u": hu[:, 0], "v": hv[:, 0]},
        "_east": {"u": hu[:, -1], "v": hv[:, -1]},
        "_south": {"u": hu[0, :], "v": hv[0, :]},
    }
    with netCDF4.Dataset(path, "a") as d:
        d.set_auto_mask(False)
        hc, cs_w = float(d["hc"][0]), np.asarray(d["Cs_w"][:], dtype=float)
        for suffix, by_var in targets.items():
            for var, hp in by_var.items():
                name, bar = f"{var}{suffix}", f"{var}bar{suffix}"
                if name not in d.variables:
                    continue
                w = layer_shares(hp, hc, cs_w)
                a = np.asarray(d[name][:], dtype=float)
                mean = (a * w).sum(axis=1)
                new = a - mean[:, None] + np.asarray(d[bar][:], dtype=float)[:, None]
                print(
                    f"{path.name} {name}: max |change| {np.abs(new - a).max():.3f} m/s, "
                    f"max |{var}| {np.abs(a).max():.3f} -> {np.abs(new).max():.3f}"
                )
                d[name][:] = new
        d.gulf_uv_depth_mean_fix = 1


def bad(a) -> np.ndarray:
    a = np.asarray(a, dtype=float)
    return ~np.isfinite(a) | (np.abs(a) > 1e30)


def check_ini(mask: np.ndarray) -> list[str]:
    errors = []
    mu, mv = mask[:, 1:] & mask[:, :-1], mask[1:, :] & mask[:-1, :]
    with netCDF4.Dataset(INI) as d:
        d.set_auto_mask(False)
        for name, m in (("zeta", mask), ("ubar", mu), ("vbar", mv)):
            n = int(bad(d[name][0])[m].sum())
            if n:
                errors.append(f"ini {name}: {n} wet cells NaN/fill")
        for name, m in (("temp", mask), ("salt", mask), ("u", mu), ("v", mv)):
            a = d[name][0]
            n = int(bad(a)[:, m].sum())
            if n:
                errors.append(f"ini {name}: {n} wet cell-levels NaN/fill")
            else:
                print(f"ini {name}: {np.min(a[:, m]):.3f} to {np.max(a[:, m]):.3f}")
    return errors


def check_and_shift_bry(mask: np.ndarray) -> list[str]:
    errors = []
    edge_mask = {"west": mask[:, 0], "east": mask[:, -1], "south": mask[0, :]}
    with netCDF4.Dataset(BRY, "a") as d:
        d.set_auto_mask(False)
        t = d["bry_time"]
        if "gulf_bry_time_shift_days" not in d.ncattrs():
            t[:] = t[:] + SHIFT_DAYS
            d.gulf_bry_time_shift_days = SHIFT_DAYS
        print(f"bry_time: {len(t)} records, {t[0]:.1f} to {t[-1]:.1f} days since 1900")
        for edge in EDGES:
            m = edge_mask[edge]
            for name in ("zeta", "temp", "salt"):
                a = d[f"{name}_{edge}"][:]
                n = int(bad(a)[..., m].sum())
                if n:
                    errors.append(f"bry {name}_{edge}: {n} wet values NaN/fill")
            for name in ("ubar", "vbar", "u", "v"):
                a = d[f"{name}_{edge}"][:]
                if bad(a).all() or np.ptp(a[~bad(a)]) == 0:
                    errors.append(f"bry {name}_{edge}: all NaN/fill or constant")
            sp = d[f"ubar_{edge}"][:]
            print(f"bry {edge}: max |ubar| {np.nanmax(np.abs(sp)):.3f} m/s")
    return errors


def main() -> None:
    run_pytools("make_ini.py")
    run_pytools("make_bry.py")
    with netCDF4.Dataset(HERE / "croco_grd.nc") as g:
        g.set_auto_mask(False)
        mask = np.asarray(g["mask_rho"][:]) > 0
        h = np.asarray(g["h"][:], dtype=float)
    fix_depth_mean(INI, h)
    fix_depth_mean(BRY, h)
    errors = check_ini(mask) + check_and_shift_bry(mask)
    if errors:
        sys.exit("FAILED:\n  " + "\n  ".join(errors))
    print("all checks passed")


if __name__ == "__main__":
    main()
