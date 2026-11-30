"""Agreed 00b numbers and figures from croco_his.nc.

Same numbers as 00a (reuses ../00a_uniform/analyze.py), plus:
- analysis_regions.png: max |u| vs time over shelf (h < 200 m), slope (200-3000 m), deep (> 3000 m);
- analysis_map.png: max |u| over the water column at the last output;
- surface_speed.mp4: hourly surface speed. Usage: python analyze.py
"""

import importlib.util
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("a00", HERE.parent / "00a_uniform" / "analyze.py")
a00 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a00)
a00.HERE = HERE  # write analysis.txt, analysis_timeseries.png, analysis_map.png here

REGIONS = {
    "shelf (h < 200 m)": (-10, 200),
    "slope (200-3000 m)": (200, 3000),
    "deep (> 3000 m)": (3000, 1e4),
}


def to_rho(u, v):
    """u (.., ny, nx-1), v (.., ny-1, nx) -> speed at interior rho points (.., ny-2, nx-2)."""
    ur = 0.5 * (u[..., 1:-1, 1:] + u[..., 1:-1, :-1])
    vr = 0.5 * (v[..., 1:, 1:-1] + v[..., :-1, 1:-1])
    return np.hypot(ur, vr)


def region_series(u, hu):
    """max |u| per output in each depth band, u: (time, N, ny, nx-1), hu at u points."""
    out = {}
    colmax = np.nanmax(np.abs(u), axis=1)
    for name, (lo, hi) in REGIONS.items():
        sel = (hu > lo) & (hu <= hi)
        out[name] = np.array([np.nanmax(np.where(sel, c, np.nan)) for c in colmax])
    return out


def movie(speed, lon, lat, times, path):
    frames = HERE / "frames"
    frames.mkdir(exist_ok=True)
    vmax = np.nanpercentile(speed, 99.9) * 1e3
    for k in range(speed.shape[0]):
        fig, ax = plt.subplots(figsize=(7, 8))
        im = ax.pcolormesh(
            lon, lat, 1e3 * speed[k], vmin=0, vmax=vmax, cmap="magma", shading="auto"
        )
        fig.colorbar(im, ax=ax, label="surface speed (mm/s)")
        ax.set_title(f"00b surface speed, t = {times[k]:.0f} h")
        ax.set_aspect(1 / np.cos(np.deg2rad(58)))
        fig.savefig(frames / f"f{k:03d}.png", dpi=90)
        plt.close(fig)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "4", "-i", str(frames / "f%03d.png"),
         "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )  # fmt: skip


def main() -> None:
    a00.main()
    with (
        netCDF4.Dataset(HERE / "croco_his.nc") as nc,
        netCDF4.Dataset(HERE.parent / "croco_grd.nc") as g,
    ):
        nc.set_auto_mask(False)
        times = (nc["time"][:] - nc["time"][0]) / 3600.0
        lon, lat, h = g["lon_rho"][:], g["lat_rho"][:], g["h"][:]
        u, v = a00.clean(nc["u"][:]), a00.clean(nc["v"][:])
    hu = 0.5 * (h[:, 1:] + h[:, :-1])
    series = region_series(u, hu)
    lines = [f"{name}: max |u| at 24 h {1e3 * s[-1]:.2f} mm/s, peak {1e3 * np.nanmax(s):.2f} mm/s"
             for name, s in series.items()]  # fmt: skip
    with (HERE / "analysis.txt").open("a") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    fig, ax = plt.subplots(figsize=(8, 4.5))
    for name, s in series.items():
        ax.plot(times, 1e3 * s, "o-", ms=3, label=name)
    ax.set_xlabel("time (h)")
    ax.set_ylabel("max |u| (mm/s)")
    ax.legend()
    ax.set_title("00b: stratified at rest, max |u| by depth band")
    fig.tight_layout()
    fig.savefig(HERE / "analysis_regions.png", dpi=120)
    plt.close(fig)

    speed = to_rho(u[:, -1], v[:, -1])
    movie(speed, lon[1:-1, 1:-1], lat[1:-1, 1:-1], times, HERE / "surface_speed.mp4")
    print(f"wrote {HERE / 'surface_speed.mp4'}")


if __name__ == "__main__":
    main()
