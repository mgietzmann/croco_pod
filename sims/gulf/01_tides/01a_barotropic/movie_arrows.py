"""Movie of a 01a run: sea level (left) and depth-mean current with arrows (right), hourly.

Arrows show ubar/vbar direction and speed on every STRIDE-th cell (the grid is plain lon/lat, so
xi = east and eta = north). Grey = land, white = dry.
Usage: python movie_arrows.py [RUN_DIR]   (default: run10d_vadv) -> RUN_DIR/tide_movie_arrows.mp4
"""

import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

SCRIPT = Path(__file__).resolve().parent
RUN = SCRIPT / (sys.argv[1] if len(sys.argv) > 1 else "run10d_vadv")
GRID = SCRIPT.parents[1] / "00_grid_rest" / "croco_grd.nc"
STRIDE = 5  # cells between arrows (~20 km)
ARROW_SCALE = 12.0  # m/s per figure width unit for quiver: smaller = longer arrows


def clean(a):
    a = np.asarray(a, dtype=float)
    a[np.abs(a) > 900] = np.nan
    return a


def to_rho(ubar, vbar):
    """ubar (ny, nx-1), vbar (ny-1, nx) -> u, v at interior rho points, NaN on the edges."""
    u = np.full((ubar.shape[0], ubar.shape[1] + 1), np.nan)
    v = np.full_like(u, np.nan)
    u[1:-1, 1:-1] = 0.5 * (ubar[1:-1, 1:] + ubar[1:-1, :-1])
    v[1:-1, 1:-1] = 0.5 * (vbar[1:, 1:-1] + vbar[:-1, 1:-1])
    return u, v


def main() -> None:
    g = netCDF4.Dataset(GRID)
    g.set_auto_mask(False)
    lon, lat, mask = g["lon_rho"][:], g["lat_rho"][:], g["mask_rho"][:]
    angle = float(np.abs(g["angle"][:]).max()) if "angle" in g.variables else 0.0
    if angle > 1e-6:
        sys.exit(f"grid is rotated (max |angle| {angle}); rotate u, v before plotting")
    land = np.where(mask == 0, 1.0, np.nan)
    d = netCDF4.Dataset(RUN / "croco_his.nc")
    d.set_auto_mask(False)
    hours = (d["time"][:] - d["time"][0]) / 3600
    sl = np.s_[2:-2:STRIDE, 2:-2:STRIDE]
    frames = RUN / "frames_arrows"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    for k in range(len(hours)):
        z = clean(d["zeta"][k])
        u, v = to_rho(clean(d["ubar"][k]), clean(d["vbar"][k]))
        speed = np.hypot(u, v)
        fig, axs = plt.subplots(1, 2, figsize=(14, 7))
        im0 = axs[0].pcolormesh(lon, lat, z, cmap="RdBu_r", vmin=-4, vmax=4, shading="auto")
        im1 = axs[1].pcolormesh(lon, lat, speed, cmap="magma", vmin=0, vmax=2, shading="auto")
        q = axs[1].quiver(
            lon[sl], lat[sl], u[sl], v[sl], color="cyan", scale=ARROW_SCALE, width=0.0022,
            headwidth=3.5, headlength=4,
        )  # fmt: skip
        axs[1].quiverkey(q, 0.84, 1.02, 1.0, "1 m/s", labelpos="E", color="k")
        for ax, im, label in ((axs[0], im0, "sea level (m)"), (axs[1], im1, "depth-mean speed (m/s)")):
            ax.pcolormesh(lon, lat, land, cmap="Greys", vmin=0, vmax=2, shading="auto")
            fig.colorbar(im, ax=ax, label=label, shrink=0.8)
            ax.set_aspect(1 / np.cos(np.deg2rad(58)))
        fig.suptitle(f"gulf 01a tides, {hours[k]:5.0f} h after 2022-08-01 00:00 UTC "
                     "(grey = land, white = dry)")  # fmt: skip
        fig.savefig(frames / f"f{k:04d}.png", dpi=80)
        plt.close(fig)
    out = RUN / "tide_movie_arrows.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", str(frames / "f%04d.png"),
         "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", str(out)],
        check=True,
    )  # fmt: skip
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
