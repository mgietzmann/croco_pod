"""Stratification outputs for 01b (see ../NOTES.md), from croco_his.nc:

7. T/S overshoots: values outside the initial range, per hour (count of wet cells, largest excursion);
8. tidal mixing: top-minus-bottom density difference, initial vs after 10 days, map + mixed area.
   Density from a linear equation of state, drho = rho0 (beta dS - alpha dT), alpha 1.6e-4 /K,
   beta 7.7e-4: typical for 3-13 C and S 31-35; a few % off, enough to see mixed vs stratified;
9. baroclinic currents: max |u - ubar| per depth band per hour, vs 00b's pressure-gradient error;
10. movie: surface temperature and surface speed with arrows.

Outputs: analysis_strat.txt, strat_timeseries.png, strat_mixing.png, surface_movie.mp4.
Usage: python analyze_strat.py
"""

import shutil
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
GRID = HERE.parents[1] / "00_grid_rest" / "croco_grd.nc"
RHO0, ALPHA, BETA = 1025.0, 1.6e-4, 7.7e-4
MIXED = 0.1  # kg/m3 top-bottom difference counted as "mixed"
BANDS = {"shelf (h < 200 m)": (-10, 200), "slope (200-3000 m)": (200, 3000), "deep (> 3000 m)": (3000, 1e4)}
PGF_00B = {"shelf (h < 200 m)": 0.069, "slope (200-3000 m)": 0.133, "deep (> 3000 m)": 0.046}  # 00b, 24 h
STRIDE, ARROW_SCALE = 5, 12.0


def clean(a):
    a = np.asarray(a, dtype=float)
    a[np.abs(a) > 900] = np.nan
    return a


def u_rho(u, v):
    """(.., ny, nx-1), (.., ny-1, nx) -> u, v at interior rho points, NaN edges."""
    shape = u.shape[:-1] + (u.shape[-1] + 1,)
    ur, vr = np.full(shape, np.nan), np.full(shape, np.nan)
    ur[..., 1:-1, 1:-1] = 0.5 * (u[..., 1:-1, 1:] + u[..., 1:-1, :-1])
    vr[..., 1:-1, 1:-1] = 0.5 * (v[..., 1:, 1:-1] + v[..., :-1, 1:-1])
    return ur, vr


def drho_top_bottom(d, k, wet):
    t, s = clean(d["temp"][k]), clean(d["salt"][k])
    dr = RHO0 * (BETA * (s[0] - s[-1]) - ALPHA * (t[0] - t[-1]))  # bottom minus top
    return np.where(wet, dr, np.nan)


def overshoots(d, k, wet, rng):
    out = {}
    for name in ("temp", "salt"):
        f = clean(d[name][k])[:, wet]
        lo, hi = rng[name]
        bad = (f < lo - 1e-6) | (f > hi + 1e-6)
        exc = max(np.nanmax(f) - hi, lo - np.nanmin(f), 0.0)
        out[name] = (int(bad.sum()), float(exc))
    return out


def baroclinic(d, k, h, wet):
    u, v = u_rho(clean(d["u"][k]), clean(d["v"][k]))
    ub, vb = u_rho(clean(d["ubar"][k]), clean(d["vbar"][k]))
    dev = np.nanmax(np.hypot(u - ub, v - vb), axis=0)
    return {b: np.nanmax(np.where(wet & (h > lo) & (h <= hi), dev, np.nan)) for b, (lo, hi) in BANDS.items()}


def mixing_figure(grid, dr0, dr1, path):
    fig, axs = plt.subplots(1, 2, figsize=(14, 7))
    land = np.where(grid["mask_rho"] == 0, 1.0, np.nan)
    for ax, dr, title in ((axs[0], dr0, "initial"), (axs[1], dr1, "after 10 days (mean of last 25 h)")):
        im = ax.pcolormesh(grid["lon_rho"], grid["lat_rho"], dr, cmap="viridis", vmin=0, vmax=3, shading="auto")
        ax.pcolormesh(grid["lon_rho"], grid["lat_rho"], land, cmap="Greys", vmin=0, vmax=2, shading="auto")
        ax.contour(grid["lon_rho"], grid["lat_rho"], dr, levels=[MIXED], colors="w", linewidths=0.8)
        ax.set_title(f"bottom - top density, {title}; white: {MIXED} kg/m³", fontsize=10)
        ax.set_aspect(1 / np.cos(np.deg2rad(58)))
        fig.colorbar(im, ax=ax, label="kg/m³", shrink=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def movie(d, grid, hours, path):
    frames = HERE / "frames_surface"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    lon, lat = grid["lon_rho"], grid["lat_rho"]
    land = np.where(grid["mask_rho"] == 0, 1.0, np.nan)
    sl = np.s_[2:-2:STRIDE, 2:-2:STRIDE]
    for k in range(len(hours)):
        sst = clean(d["temp"][k, -1])
        u, v = u_rho(clean(d["u"][k, -1]), clean(d["v"][k, -1]))
        fig, axs = plt.subplots(1, 2, figsize=(14, 7))
        im0 = axs[0].pcolormesh(lon, lat, sst, cmap="RdYlBu_r", vmin=4, vmax=13, shading="auto")
        im1 = axs[1].pcolormesh(lon, lat, np.hypot(u, v), cmap="magma", vmin=0, vmax=2, shading="auto")
        q = axs[1].quiver(lon[sl], lat[sl], u[sl], v[sl], color="cyan", scale=ARROW_SCALE, width=0.0022,
                          headwidth=3.5, headlength=4)  # fmt: skip
        axs[1].quiverkey(q, 0.84, 1.02, 1.0, "1 m/s", labelpos="E", color="k")
        for ax, im, label in ((axs[0], im0, "surface temperature (°C)"), (axs[1], im1, "surface speed (m/s)")):
            ax.pcolormesh(lon, lat, land, cmap="Greys", vmin=0, vmax=2, shading="auto")
            fig.colorbar(im, ax=ax, label=label, shrink=0.8)
            ax.set_aspect(1 / np.cos(np.deg2rad(58)))
        fig.suptitle(f"gulf 01b tides + stratification, {hours[k]:5.0f} h after 2022-08-01 00:00 UTC "
                     "(grey = land, white = dry)")  # fmt: skip
        fig.savefig(frames / f"f{k:04d}.png", dpi=80)
        plt.close(fig)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", str(frames / "f%04d.png"),
         "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )  # fmt: skip


def main() -> None:
    g = netCDF4.Dataset(GRID)
    g.set_auto_mask(False)
    grid = {k: g[k][:] for k in ("h", "mask_rho", "lon_rho", "lat_rho", "pm", "pn")}
    wet = grid["mask_rho"] > 0
    area = 1 / (grid["pm"] * grid["pn"]) / 1e6
    d = netCDF4.Dataset(HERE / "croco_his.nc")
    d.set_auto_mask(False)
    hours = (d["time"][:] - d["time"][0]) / 3600
    nt = len(hours)
    rng = {n: (np.nanmin(clean(d[n][0])[:, wet]), np.nanmax(clean(d[n][0])[:, wet])) for n in ("temp", "salt")}

    over, bc = [], []
    for k in range(nt):
        over.append(overshoots(d, k, wet, rng))
        bc.append(baroclinic(d, k, grid["h"], wet))
    lines = [f"Initial range: temp {rng['temp'][0]:.3f}-{rng['temp'][1]:.3f} C, salt "
             f"{rng['salt'][0]:.3f}-{rng['salt'][1]:.3f}"]  # fmt: skip
    for n in ("temp", "salt"):
        cells = [o[n][0] for o in over]
        exc = [o[n][1] for o in over]
        k = int(np.argmax(exc))
        lines.append(f"7. {n} outside the initial range: max {max(cells)} cell-levels in one hour, in "
                     f"{sum(c > 0 for c in cells)} of {nt} hours; largest excursion {max(exc):.4f} at hour {hours[k]:.0f}")  # fmt: skip

    dr0 = drho_top_bottom(d, 0, wet)
    dr1 = np.nanmean([drho_top_bottom(d, k, wet) for k in range(nt - 25, nt)], axis=0)
    mixing_figure(grid, dr0, dr1, HERE / "strat_mixing.png")
    for label, dr in (("initial", dr0), ("after 10 d", dr1)):
        lines.append(f"8. bottom-top density {label}: mixed (< {MIXED} kg/m3) area {np.nansum(area[dr < MIXED]):.0f} km2 "
                     f"(shelf < 200 m: {np.nansum(area[(dr < MIXED) & (grid['h'] < 200)]):.0f} km2); "
                     f"inverted (< -0.01) {np.nansum(area[dr < -0.01]):.0f} km2")  # fmt: skip

    for b in BANDS:
        ser = np.array([x[b] for x in bc])
        lines.append(f"9. {b}: max |u - ubar| {np.nanmax(ser):.3f} m/s at hour {hours[int(np.nanargmax(ser))]:.0f}; "
                     f"mean of hourly maxima {np.nanmean(ser):.3f}; 00b PGF error (max |u|, 24 h) {PGF_00B[b]:.3f}")  # fmt: skip

    fig, axs = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    for n, c in (("temp", "C3"), ("salt", "C0")):
        axs[0].plot(hours, [o[n][0] for o in over], color=c, label=n)
    axs[0].set_ylabel("cell-levels outside initial range")
    axs[0].legend(fontsize=8)
    for b in BANDS:
        axs[1].plot(hours, [x[b] for x in bc], label=b)
    axs[1].set_ylabel("max |u - ubar| (m/s)")
    axs[1].legend(fontsize=8)
    axs[1].set_xlabel("hours after 2022-08-01 00:00 UTC")
    fig.tight_layout()
    fig.savefig(HERE / "strat_timeseries.png", dpi=110)
    plt.close(fig)

    movie(d, grid, hours, HERE / "surface_movie.mp4")
    lines.append("10. surface_movie.mp4 (surface temperature, surface speed with arrows; hourly, 8 frames/s)")
    (HERE / "analysis_strat.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
