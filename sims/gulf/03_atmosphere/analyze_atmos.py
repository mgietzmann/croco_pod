"""Atmosphere outputs for a gulf 03 run (see NOTES.md):

2. model SST (top level, hourly croco_surf.nc) vs measured water temperature (NDBC stdmet WTMP,
   hourly) at the buoys in the box, for this run and for 02a (no atmosphere) over the same hours;
3. movie: SST and surface currents (left), wind (right, from the bulk file), hourly;
4. daily-mean surface fluxes from croco_avg.nc: net heat, shortwave, longwave, latent, sensible
   (positive = into the ocean), and wind stress, as maps of the run mean.
Outputs 1 and 5: ../02_currents/analyze.py and ../01_tides/01a_barotropic/{analyze,noaa_compare}.py.

Outputs in the run folder: analysis_atmos.txt, sst_buoys.png, fluxes.png, atmos_movie.mp4.
Usage: python analyze_atmos.py RUN_DIR
"""

import datetime
import gzip
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
RUN = HERE / sys.argv[1]
RUN_02A = HERE.parent / "02_currents" / "02a_currents"
GRID = HERE / "croco_grd.nc"
BULK = HERE / "hrrr_ak_bulk_2022-07-31T21_2022-09-01T00.nc"
NDBC = HERE.parents[2] / "data/atmosphere/gulf_of_alaska/raw/ndbc"
ORIGIN = datetime.datetime(1900, 1, 1)
BUOYS = {  # id: (lat, lon, name); see data/atmosphere/gulf_of_alaska/check_buoys.py
    "46001": (56.296, -148.027, "western gulf, deep"),
    "46078": (55.561, -152.599, "Albatross Bank"),
    "46077": (57.869, -154.211, "Shelikof Strait"),
    "46108": (59.598, -151.828, "lower Cook Inlet"),
    "46076": (59.508, -148.005, "Cape Cleare"),
    "46061": (60.231, -146.840, "Seal Rocks"),
    "46060": (60.571, -146.795, "West Orca Bay (PWS)"),
    "46081": (60.802, -148.283, "western PWS"),
}
FLUXES = {  # avg-file variable: title (CROCO: positive = into the ocean); net = their sum
    "radsw": "shortwave", "shflx_rlw": "longwave", "shflx_lat": "latent", "shflx_sen": "sensible",
}  # fmt: skip
STRIDE, ARROW_SCALE, WIND_SCALE = 5, 6.0, 150.0


def clean(a):
    a = np.asarray(a, dtype=float)
    a[np.abs(a) > 900] = np.nan
    return a


def u_rho(u, v):
    shape = u.shape[:-1] + (u.shape[-1] + 1,)
    ur, vr = np.full(shape, np.nan), np.full(shape, np.nan)
    ur[..., 1:-1, 1:-1] = 0.5 * (u[..., 1:-1, 1:] + u[..., 1:-1, :-1])
    vr[..., 1:-1, 1:-1] = 0.5 * (v[..., 1:, 1:-1] + v[..., :-1, 1:-1])
    return ur, vr


def times_of(nc, name):
    return [
        (ORIGIN + datetime.timedelta(seconds=round(float(s)))).replace(second=0)
        for s in nc[name][:]
    ]


def buoy_wtmp(sid: str, year: int) -> dict:
    """{hour: water temperature [C]} from the cached NDBC stdmet file (hh:50 records, on the hour)."""
    out = {}
    path = NDBC / f"{sid}h{year}.txt.gz"
    if not path.exists():
        return out
    with gzip.open(path, "rt") as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            f = line.split()
            t = datetime.datetime(*(int(x) for x in f[:5]))
            if t.minute == 50 and float(f[14]) < 99:
                out[t + datetime.timedelta(minutes=10)] = float(f[14])
    return out


def sst_series(run: Path, j, i, hours):
    with netCDF4.Dataset(run / "croco_surf.nc") as s:
        s.set_auto_mask(False)
        idx = {t: k for k, t in enumerate(times_of(s, "scrum_time"))}
        return np.array(
            [clean(s["temp"][idx[t], j, i]) if t in idx else np.nan for t in hours]
        )


def sst_vs_buoys(grid, lines):
    with netCDF4.Dataset(RUN / "croco_surf.nc") as s:
        hours = times_of(s, "scrum_time")
    wet = grid["mask_rho"] > 0
    fig, axs = plt.subplots(len(BUOYS), 1, figsize=(11, 2 * len(BUOYS)), sharex=True)
    lines.append(
        "2. SST vs buoy water temperature (model - buoy): mean / rms [C], this run | 02a"
    )
    for ax, (sid, (la, lo, name)) in zip(axs, BUOYS.items()):
        km = np.hypot(
            (grid["lat_rho"] - la) * 111.2,
            (grid["lon_rho"] - lo) * 111.2 * np.cos(np.deg2rad(la)),
        )
        j, i = np.unravel_index(np.argmin(np.where(wet, km, np.inf)), km.shape)
        obs = buoy_wtmp(sid, hours[0].year)
        o = np.array([obs.get(t, np.nan) for t in hours])
        m = sst_series(RUN, j, i, hours)
        m02 = (
            sst_series(RUN_02A, j, i, hours)
            if (RUN_02A / "croco_surf.nc").exists()
            else m * np.nan
        )
        days = [(t - hours[0]).total_seconds() / 86400 for t in hours]
        ax.plot(days, o, "k", lw=1, label="buoy")
        ax.plot(days, m, "C3", lw=1, label=RUN.name)
        ax.plot(days, m02, "C0", lw=0.8, ls="--", label="02a (no atmosphere)")
        ax.set_title(
            f"{sid} {name} (cell {km[j, i]:.1f} km away)", fontsize=8, loc="left"
        )
        stats = []
        for series in (m, m02):
            d = series - o
            ok = np.isfinite(d)
            stats.append(
                f"{np.mean(d[ok]):+.2f} / {np.sqrt(np.mean(d[ok] ** 2)):.2f}"
                if ok.sum() > 24
                else "n/a"
            )
        lines.append(
            f"   {sid} {name:22s} {stats[0]:>14s} | {stats[1]:>14s}  (n {int(np.isfinite(o).sum())})"
        )
    axs[0].legend(fontsize=7, loc="upper right")
    axs[-1].set_xlabel(f"days after {hours[0]:%Y-%m-%d %H:%M}")
    fig.tight_layout()
    fig.savefig(RUN / "sst_buoys.png", dpi=100)
    plt.close(fig)


def flux_maps(grid, lines):
    with netCDF4.Dataset(RUN / "croco_avg.nc") as a:
        a.set_auto_mask(False)
        have = [v for v in FLUXES if v in a.variables]
        means = {v: np.nanmean(clean(a[v][:]), axis=0) for v in have}
        if len(have) == len(FLUXES):
            means["net"] = sum(means[v] for v in FLUXES)
            have = ["net", *have]
        stress = None
        if "sustr" in a.variables and "svstr" in a.variables:
            stress = u_rho(
                np.nanmean(clean(a["sustr"][:]), axis=0),
                np.nanmean(clean(a["svstr"][:]), axis=0),
            )
        ndays = len(a["scrum_time"])
    wet = grid["mask_rho"] > 0
    land = np.where(wet, np.nan, 1.0)
    panels = len(have) + (stress is not None)
    fig, axs = plt.subplots(1, panels, figsize=(4.6 * panels, 5.5), squeeze=False)
    lines.append(
        f"4. surface fluxes, mean of {ndays} daily means over wet cells (W/m2, + into the ocean):"
    )
    for ax, v in zip(axs[0], have):
        f = np.where(wet, means[v], np.nan)
        lim = np.nanpercentile(np.abs(f), 98)
        im = ax.pcolormesh(
            grid["lon_rho"],
            grid["lat_rho"],
            f,
            cmap="RdBu_r",
            vmin=-lim,
            vmax=lim,
            shading="auto",
        )
        fig.colorbar(im, ax=ax, shrink=0.7, label="W/m²")
        ax.set_title(FLUXES.get(v, "net heat flux"), fontsize=9)
        lines.append(
            f"   {FLUXES.get(v, 'net heat flux'):14s} mean {np.nanmean(f):+7.1f}, 2-98 % {np.nanpercentile(f, 2):+7.1f} to {np.nanpercentile(f, 98):+7.1f}"
        )
    if stress is not None:
        ax = axs[0][-1]
        sx, sy = stress
        mag = np.where(
            wet, np.hypot(sx, sy), np.nan
        )  # sustr, svstr in N/m2 in the avg file
        im = ax.pcolormesh(
            grid["lon_rho"], grid["lat_rho"], mag, cmap="viridis", shading="auto"
        )
        sl = np.s_[2:-2:STRIDE, 2:-2:STRIDE]
        ax.quiver(
            grid["lon_rho"][sl],
            grid["lat_rho"][sl],
            sx[sl],
            sy[sl],
            color="w",
            width=0.003,
        )
        fig.colorbar(im, ax=ax, shrink=0.7, label="N/m²")
        ax.set_title("wind stress (mean)", fontsize=9)
        lines.append(
            f"   wind stress    mean {np.nanmean(mag):.3f} N/m2, max {np.nanmax(mag):.3f}"
        )
    for ax in axs[0]:
        ax.pcolormesh(
            grid["lon_rho"],
            grid["lat_rho"],
            land,
            cmap="Greys",
            vmin=0,
            vmax=2,
            shading="auto",
        )
        ax.set_aspect(1 / np.cos(np.deg2rad(58)))
    fig.tight_layout()
    fig.savefig(RUN / "fluxes.png", dpi=95)
    plt.close(fig)


def movie(grid, lines):
    s = netCDF4.Dataset(RUN / "croco_surf.nc")
    s.set_auto_mask(False)
    b = netCDF4.Dataset(BULK)
    b.set_auto_mask(False)
    bt = {(ORIGIN + datetime.timedelta(days=float(x))).replace(microsecond=0, second=0): k
          for k, x in enumerate(b["bulk_time"][:])}  # fmt: skip
    hours = times_of(s, "scrum_time")
    frames = RUN / "frames_atmos"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    lon, lat = grid["lon_rho"], grid["lat_rho"]
    land = np.where(grid["mask_rho"] == 0, 1.0, np.nan)
    sl = np.s_[2:-2:STRIDE, 2:-2:STRIDE]
    for k, t in enumerate(hours):
        u, v = u_rho(clean(s["u"][k]), clean(s["v"][k]))
        fig, axs = plt.subplots(1, 2, figsize=(14, 7))
        im0 = axs[0].pcolormesh(
            lon,
            lat,
            clean(s["temp"][k]),
            cmap="RdYlBu_r",
            vmin=6,
            vmax=16,
            shading="auto",
        )
        q = axs[0].quiver(
            lon[sl], lat[sl], u[sl], v[sl], color="k", scale=ARROW_SCALE, width=0.0022
        )
        axs[0].quiverkey(q, 0.84, 1.02, 0.5, "current 0.5 m/s", labelpos="E")
        fig.colorbar(im0, ax=axs[0], label="SST (°C)", shrink=0.8)
        if t in bt:
            wu, wv = b["uwnd"][bt[t]], b["vwnd"][bt[t]]
            im1 = axs[1].pcolormesh(
                lon,
                lat,
                np.hypot(wu, wv),
                cmap="viridis",
                vmin=0,
                vmax=20,
                shading="auto",
            )
            w = axs[1].quiver(
                lon[sl],
                lat[sl],
                wu[sl],
                wv[sl],
                color="w",
                scale=WIND_SCALE,
                width=0.0022,
            )
            axs[1].quiverkey(w, 0.84, 1.02, 10, "wind 10 m/s", labelpos="E")
            fig.colorbar(im1, ax=axs[1], label="10 m wind speed (m/s)", shrink=0.8)
        for ax in axs:
            ax.pcolormesh(lon, lat, land, cmap="Greys", vmin=0, vmax=2, shading="auto")
            ax.set_aspect(1 / np.cos(np.deg2rad(58)))
        fig.suptitle(f"gulf {RUN.name}, {t:%Y-%m-%d %H:%M} UTC")
        fig.savefig(frames / f"f{k:04d}.png", dpi=80)
        plt.close(fig)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", str(frames / "f%04d.png"),
         "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", str(RUN / "atmos_movie.mp4")],
        check=True,
    )  # fmt: skip
    lines.append("3. atmos_movie.mp4 (hourly SST + surface currents, 10 m wind)")


def main() -> None:
    g = netCDF4.Dataset(GRID)
    g.set_auto_mask(False)
    grid = {k: g[k][:] for k in ("h", "mask_rho", "lon_rho", "lat_rho")}
    lines = []
    sst_vs_buoys(grid, lines)
    flux_maps(grid, lines)
    movie(grid, lines)
    (RUN / "analysis_atmos.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
