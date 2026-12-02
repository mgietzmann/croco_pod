"""Agreed numbers and figures for a 01a run (see ../NOTES.md), from croco_his.nc and croco.log.

1. stability and s/step (croco.log);
2. max vertical Courant |omega| dt / Hz per hour, and where;
3. wet/dry: dry area in Cook Inlet per hour (dry cells are written as +-999);
4. boundary: max |ubar| within 10 cells of each open edge per hour, and where;
5. sea level at points vs FES (the 8 waves of data/tides/gulf_of_alaska (repo root) summed with utide's astronomical
   arguments and nodal corrections), compared after the 1-day tide ramp. A point next to an open edge
   checks the prediction itself: it should match closely, since the edge is forced with FES;
6. movie: sea level and depth-mean speed, hourly.

Outputs: analysis.txt, analysis_points.png, analysis_timeseries.png, tide_movie.mp4.
Usage: python analyze.py [RUN_DIR]   (default: this folder; e.g. run10d_nofilter)
"""

import datetime
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
from utide._time_conversion import _normalize_time
from utide._ut_constants import ut_constants
from utide.harmonics import FUV

SCRIPT = Path(__file__).resolve().parent
HERE = (SCRIPT / sys.argv[1]).resolve() if len(sys.argv) > 1 else SCRIPT
GRID = SCRIPT.parents[1] / "00_grid_rest" / "croco_grd.nc"
FES = SCRIPT.parents[3] / "data" / "tides" / "gulf_of_alaska" / "fes2022b_h"
WAVES = ("M2", "S2", "N2", "K2", "K1", "O1", "P1", "Q1")
ORIGIN = datetime.datetime(1900, 1, 1)
SKIP_DAYS = 1.5  # tide ramp is tanh(days): 0.91 at day 1.5
EDGE = 10  # cells
POINTS = {  # name: (lat, lon); the nearest model cell deeper than MIN_H is used
    "west edge (2 cells in)": (56.0, -155.95),
    "deep 55N 148W": (55.0, -148.0),
    "Kodiak": (57.73, -152.51),
    "Seward": (60.10, -149.43),
    "Cordova": (60.56, -145.75),
    "Seldovia": (59.44, -151.72),
    "Nikiski": (60.68, -151.40),
    "Anchorage": (61.24, -149.89),
}
MIN_H = 8.0  # m, so the point stays wet
COOK = {"lat": (59.0, 61.6), "lon": (-154.5, -149.0)}


def clean(a):
    a = np.asarray(a, dtype=float)
    a[np.abs(a) > 900] = np.nan
    return a


def load():
    g = netCDF4.Dataset(GRID)
    g.set_auto_mask(False)
    grid = {k: g[k][:] for k in ("h", "mask_rho", "lon_rho", "lat_rho", "pm", "pn")}
    d = netCDF4.Dataset(HERE / "croco_his.nc")
    d.set_auto_mask(False)
    return grid, d


def to_rho(u, v):
    """ubar (.., ny, nx-1), vbar (.., ny-1, nx) -> speed at rho points, edges NaN."""
    s = np.full(u.shape[:-1] + (u.shape[-1] + 1,), np.nan)
    ur = 0.5 * (u[..., 1:-1, 1:] + u[..., 1:-1, :-1])
    vr = 0.5 * (v[..., 1:, 1:-1] + v[..., :-1, 1:-1])
    s[..., 1:-1, 1:-1] = np.hypot(ur, vr)
    return s


def read_dt():
    """dt [s] from croco.in's time_stepping line."""
    lines = (HERE / "croco.in").read_text().splitlines()
    i = next(n for n, line in enumerate(lines) if line.startswith("time_stepping:"))
    return float(lines[i + 1].split()[1])


DT = None  # set in main() from croco.in


def log_numbers():
    text = (HERE / "croco.log").read_text()
    done = "MAIN: DONE" in text
    wall = re.search(r"wall (\d+) s", text)
    steps = re.search(r"Ntimes from date_start and date_end:\s+(\d+)", text)
    return done, int(wall.group(1)) if wall else None, int(steps.group(1)) if steps else None


def vertical_courant(d, grid, k):
    cs_w, hc = d["Cs_w"][:], float(d["hc"][:])
    n = len(cs_w) - 1
    sc_w = (np.arange(n + 1) - n) / n
    h = np.maximum(grid["h"], 1e-3)
    z = np.nan_to_num(clean(d["zeta"][k]))
    z0 = (hc * sc_w[:, None, None] + h * cs_w[:, None, None]) / (hc + h) * h
    hz = np.diff(z0 + z * (1 + z0 / h), axis=0)
    cu = np.abs(d["omega"][k][1:-1]) * DT / np.minimum(hz[1:], hz[:-1])
    cu[:, grid["mask_rho"] == 0] = 0
    cu = np.nan_to_num(cu, posinf=0)
    kk, j, i = np.unravel_index(np.argmax(cu), cu.shape)
    return cu.max(), j, i


def fes_prediction(times, lat, lon):
    """Sea level [m] from the 8 FES waves at (lat, lon), nearest FES point."""
    names = list(ut_constants.const.name)
    lind = [names.index(w) for w in WAVES]
    t = _normalize_time(np.array(times, dtype="datetime64[s]"))
    f, u, v = FUV(t, t[0], lind, lat, [0, 0, 0, 0])
    eta = np.zeros(len(times))
    for c, wave in enumerate(WAVES):
        with netCDF4.Dataset(FES / f"{wave.lower()}.nc") as ds:
            ds.set_auto_mask(False)
            i = np.abs(ds["lon"][:] - lon).argmin()
            j = np.abs(ds["lat"][:] - lat).argmin()
            amp, pha = ds["amplitude"][j, i] / 100.0, np.deg2rad(ds["phase"][j, i])
        eta += f[:, c] * amp * np.cos(2 * np.pi * (u[:, c] + v[:, c]) - pha)
    return eta


def nearest_wet(grid, lat, lon):
    dist = np.hypot(grid["lat_rho"] - lat, (grid["lon_rho"] - lon) * np.cos(np.deg2rad(lat)))
    dist[(grid["mask_rho"] == 0) | (grid["h"] < MIN_H)] = np.inf
    return np.unravel_index(np.argmin(dist), dist.shape)


def compare(model, fes):
    ok = np.isfinite(model)
    m, f = model[ok], fes[ok]
    lags = range(-3, 4)
    corr = [np.corrcoef(np.roll(f, s), m)[0, 1] for s in lags]
    best = list(lags)[int(np.argmax(corr))]
    return {
        "model range": m.max() - m.min(), "FES range": f.max() - f.min(),
        "std ratio": m.std() / f.std(), "rms diff": np.sqrt(np.mean((m - f) ** 2)),
        "best lag h": best, "corr": max(corr),
    }  # fmt: skip


def movie(d, grid, hours, path):
    frames = HERE / "frames"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    lon, lat = grid["lon_rho"], grid["lat_rho"]
    land = np.where(grid["mask_rho"] == 0, 1.0, np.nan)
    for k in range(len(hours)):
        z = clean(d["zeta"][k])
        s = to_rho(clean(d["ubar"][k]), clean(d["vbar"][k]))
        fig, axs = plt.subplots(1, 2, figsize=(13, 6.5))
        for ax, data, kw, label in (
            (axs[0], z, {"cmap": "RdBu_r", "vmin": -4, "vmax": 4}, "sea level (m)"),
            (axs[1], s, {"cmap": "magma", "vmin": 0, "vmax": 2}, "depth-mean speed (m/s)"),
        ):
            im = ax.pcolormesh(lon, lat, data, shading="auto", **kw)
            ax.pcolormesh(lon, lat, land, cmap="Greys", vmin=0, vmax=2, shading="auto")
            fig.colorbar(im, ax=ax, label=label, shrink=0.8)
            ax.set_aspect(1 / np.cos(np.deg2rad(58)))
        fig.suptitle(f"01a tides, {hours[k]:.0f} h after 2022-08-01 00:00 (grey = land, white = dry)")
        fig.savefig(frames / f"f{k:04d}.png", dpi=80)
        plt.close(fig)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", str(frames / "f%04d.png"),
         "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )  # fmt: skip


def main() -> None:
    global DT
    DT = read_dt()
    grid, d = load()
    secs = d["time"][:]
    nt = len(secs)
    hours = (secs - secs[0]) / 3600
    times = [ORIGIN + datetime.timedelta(seconds=float(s)) for s in secs]
    lines = []
    done, wall, steps = log_numbers()
    lines.append(f"1. MAIN: DONE {done}; wall {wall} s; {steps} steps; "
                 f"{wall / steps if wall and steps else float('nan'):.3f} s/step; {nt} hourly records")  # fmt: skip

    cell_area = 1 / (grid["pm"] * grid["pn"])
    cook = (
        (grid["lat_rho"] >= COOK["lat"][0]) & (grid["lat_rho"] <= COOK["lat"][1])
        & (grid["lon_rho"] >= COOK["lon"][0]) & (grid["lon_rho"] <= COOK["lon"][1])
        & (grid["mask_rho"] > 0)
    )  # fmt: skip
    cu, dry, edges = [], [], {"west": [], "east": [], "south": []}
    for k in range(nt):
        cu.append(vertical_courant(d, grid, k))
        z = d["zeta"][k]
        dry.append(float(cell_area[cook & (np.abs(z) > 900)].sum()) / 1e6)
        s = to_rho(clean(d["ubar"][k]), clean(d["vbar"][k]))
        for name, sl in (("west", np.s_[:, 1 : 1 + EDGE]), ("east", np.s_[:, -1 - EDGE : -1]),
                         ("south", np.s_[1 : 1 + EDGE, :])):  # fmt: skip
            band = np.where(grid["mask_rho"][sl] > 0, s[sl], np.nan)
            edges[name].append(np.nanmax(band))
    cmax = max(cu, key=lambda c: c[0])
    j, i = cmax[1], cmax[2]
    k_cmax = [c[0] for c in cu].index(cmax[0])
    lines.append(f"2. max vertical Courant {cmax[0]:.2f} at hour {hours[k_cmax]:.0f}, "
                 f"lat {grid['lat_rho'][j, i]:.2f} lon {grid['lon_rho'][j, i]:.2f} h {grid['h'][j, i]:.1f} m; "
                 f"hourly max > 1 in {sum(c[0] > 1 for c in cu)} of {nt} hours")  # fmt: skip
    lines.append(f"3. Cook Inlet dry area: max {max(dry):.0f} km2 at hour {hours[int(np.argmax(dry))]:.0f}, "
                 f"min {min(dry):.0f} km2 (water cells in the Cook Inlet box: {cell_area[cook].sum() / 1e6:.0f} km2)")  # fmt: skip
    for name, ser in edges.items():
        lines.append(f"4. {name} edge band ({EDGE} cells): max |ubar| {np.nanmax(ser):.2f} m/s at hour "
                     f"{hours[int(np.nanargmax(ser))]:.0f}")  # fmt: skip

    after = hours >= SKIP_DAYS * 24
    fig, axs = plt.subplots(len(POINTS), 1, figsize=(12, 2.0 * len(POINTS)), sharex=True)
    lines.append(f"5. sea level vs FES, hours {SKIP_DAYS * 24:.0f}-{hours[-1]:.0f} "
                 "(range = max - min; std ratio = model/FES; lag > 0: model later)")  # fmt: skip
    for ax, (name, (lat, lon)) in zip(axs, POINTS.items()):
        jj, ii = nearest_wet(grid, lat, lon)
        model = clean(d["zeta"][:, jj, ii])
        fes = fes_prediction(times, grid["lat_rho"][jj, ii], grid["lon_rho"][jj, ii])
        r = compare(model[after], fes[after])
        lines.append(
            f"   {name:24s} (lat {grid['lat_rho'][jj, ii]:.2f} lon {grid['lon_rho'][jj, ii]:.2f} "
            f"h {grid['h'][jj, ii]:6.0f}): range model {r['model range']:.2f} FES {r['FES range']:.2f} m, "
            f"std ratio {r['std ratio']:.2f}, rms diff {r['rms diff']:.2f} m, lag {r['best lag h']:+d} h, "
            f"corr {r['corr']:.3f}"
        )
        ax.plot(hours, fes, color="0.5", lw=1.2, label="FES")
        ax.plot(hours, model, color="C0", lw=1, label="model")
        ax.axvline(SKIP_DAYS * 24, color="k", lw=0.5, ls=":")
        ax.set_ylabel("m")
        ax.set_title(name, fontsize=9, loc="left")
    axs[0].legend(loc="upper right", fontsize=8)
    axs[-1].set_xlabel("hours after 2022-08-01 00:00")
    fig.tight_layout()
    fig.savefig(HERE / "analysis_points.png", dpi=110)
    plt.close(fig)

    fig, axs = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    axs[0].plot(hours, [c[0] for c in cu])
    axs[0].set_ylabel("max vertical Courant")
    axs[1].plot(hours, dry)
    axs[1].set_ylabel("Cook Inlet dry area (km²)")
    for name, ser in edges.items():
        axs[2].plot(hours, ser, label=name)
    axs[2].set_ylabel(f"max |ubar| in {EDGE}-cell edge band (m/s)")
    axs[2].legend(fontsize=8)
    axs[2].set_xlabel("hours after 2022-08-01 00:00")
    fig.tight_layout()
    fig.savefig(HERE / "analysis_timeseries.png", dpi=110)
    plt.close(fig)

    movie(d, grid, hours, HERE / "tide_movie.mp4")
    lines.append("6. tide_movie.mp4 (hourly, 8 frames/s)")
    (HERE / "analysis.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
