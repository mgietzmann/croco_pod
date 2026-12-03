"""04a river outputs, against 03a (same run without rivers).

1. Day-10 mean surface salinity (daily averages, top level): 03a, 04a, 04a - 03a, for the whole box,
   Prince William Sound + Copper, and Cook Inlet (rivers_maps.png).
2. Freshwater added, per day (daily averages): check_sources.freshwater_budget (one reference
   salinity, so moving salt around cannot count as freshwater; the change since day 1 is the clean
   measure, day 1 holds the new geometry's spin-up) against the inflow accumulated to mid-day; and by
   region, the area where the surface is >= 1 fresher than 03a.
3. Seward line (149.47W, the Alaska Coastal Current's standard section): 10-day mean salinity and
   east velocity, 03a vs 04a, and the westward transport in the inner 60 km per day (rivers_seward.png).
4. Movie: hourly surface salinity of 04a with surface currents, and 04a - 03a (rivers_movie.mp4).
5. Against GLORYS, the whole run (also past the base's end): surface salinity on days 10, 20 and the
   last (rivers_glorys_maps.png); along the Seward line, surface salinity by day and distance from the
   coast, and per day the inner-60 km mean surface salinity (run, base, GLORYS) and the run's westward
   transport (rivers_seward_days.png). GLORYS has no explicit rivers at these scales; it is a reference
   for the large-scale salinity, not the truth near the coast.

Parts 1-4 compare with the base and use only the days both runs have (03a: 10); a longer run's later
days appear only in part 5.

Usage: python analyze_rivers.py RUN_DIR BASE_DIR SOURCES_DIR
Writes analysis_rivers.txt, rivers_maps.png, rivers_seward.png, rivers_movie.mp4,
rivers_glorys_maps.png, rivers_seward_days.png into RUN_DIR.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr
from check_sources import S0, freshwater_budget
from scipy.interpolate import RegularGridInterpolator

GLORYS = (Path(__file__).resolve().parents[3]
          / "data/ocean/gulf_of_alaska/raw/glorys/glorys12_daily_2022-07-31_2022-09-01.nc")  # fmt: skip

ZOOMS = {
    "whole box": None,
    "Prince William Sound + Copper": (-149.0, -144.0, 59.5, 61.3),
    "Cook Inlet": (-154.5, -149.0, 58.8, 61.6),
}
REGIONS = {  # lon0, lon1, lat0, lat1
    "PWS + Copper": (-149.0, -144.0, 59.3, 61.3),
    "Cook Inlet": (-154.5, -149.6, 58.8, 61.6),
    "Kenai coast (outer)": (-151.0, -148.6, 58.6, 60.2),
    "Kodiak + Shelikof + AK Peninsula": (-156.0, -151.0, 54.0, 59.3),
}
SEWARD_LON, SEWARD_LAT = -149.47, (58.2, 60.0)
COAST_KM = 60.0


def clean(a):
    a = np.asarray(a, float)
    a[a < -900] = np.nan
    return a


def day_of(seconds: float) -> np.datetime64:
    """Date of a daily average stamped at its noon (seconds since 1900-01-01)."""
    return (np.datetime64("1900-01-01") + np.timedelta64(int(seconds), "s")).astype("datetime64[D]")


class Glorys:
    """GLORYS12 daily surface salinity on the model grid, by date."""

    def __init__(self, lon, lat):
        self.ds = xr.open_dataset(GLORYS)
        self.dates = self.ds.time.values.astype("datetime64[D]")
        self.pts = np.column_stack([lat.ravel(), lon.ravel()])
        self.shape = lon.shape

    def surface_salt(self, date):
        k = int(np.where(self.dates == date)[0][0])
        a = self.ds.so[k, 0].values.astype(float)
        f = RegularGridInterpolator((self.ds.latitude.values, self.ds.longitude.values), a,
                                    bounds_error=False)  # fmt: skip
        return f(self.pts).reshape(self.shape)


def main() -> None:
    run, base, src = (Path(a) for a in sys.argv[1:4])
    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    lon, lat = grd.lon_rho.values, grd.lat_rho.values
    mask = grd.mask_rho.values > 0.5
    area = 1.0 / (grd.pm.values * grd.pn.values)
    a4 = xr.open_dataset(run / "croco_avg.nc", decode_times=False)
    a3 = xr.open_dataset(base / "croco_avg.nc", decode_times=False)
    bmask = a3.mask_rho.values > 0.5
    n_all = a4.sizes["time"]
    budget = freshwater_budget(run, base, src)  # stops at the last day both runs have
    nd = len(budget)
    lines = [f"run: {n_all} daily averages; parts 1-4 vs the base over the {nd} days both have"]

    # 1. maps, day nd
    s4 = np.where(mask, clean(a4.salt[nd - 1, -1]), np.nan)
    s3 = np.where(bmask, clean(a3.salt[nd - 1, -1]), np.nan)
    fig, axs = plt.subplots(3, 3, figsize=(17, 15), constrained_layout=True)
    cm = plt.get_cmap("viridis").copy()
    cm.set_bad("0.8")
    for row, (name, box) in zip(axs, ZOOMS.items()):
        for ax, (field, title, kw) in zip(row, [
            (s3, "03a (no rivers)", {"cmap": cm, "vmin": 20, "vmax": 32.5}),
            (s4, "04a (rivers)", {"cmap": cm, "vmin": 20, "vmax": 32.5}),
            (s4 - s3, "04a - 03a", {"cmap": "RdBu", "vmin": -6, "vmax": 6}),
        ]):  # fmt: skip
            pc = ax.pcolormesh(lon, lat, field, shading="auto", **kw)
            ax.contour(lon, lat, mask, [0.5], colors="k", linewidths=0.4)
            if box:
                ax.set_xlim(box[0], box[1])
                ax.set_ylim(box[2], box[3])
            y = np.mean(ax.get_ylim())
            ax.set_aspect(1 / np.cos(np.deg2rad(y)))
            ax.set_title(f"{name}: {title}, surface S day {nd} mean")
            fig.colorbar(pc, ax=ax, shrink=0.7)
    fig.savefig(run / "rivers_maps.png", dpi=80)
    plt.close(fig)

    # 2. freshwater per day
    m1, i1 = budget[0][1], budget[0][2]
    lines.append("")
    lines.append(f"2. freshwater added (km3, one reference salinity {S0:g}): model | inflow accumulated to mid-day;"
                 " since day 1 (after the geometry spin-up) with ratio; area >= 1 fresher than 03a at the surface"
                 " (km2) by region")  # fmt: skip
    lines.append("   day  model  inflow   since day 1: model inflow ratio  " + "  ".join(f"{r:>18s}" for r in REGIONS))
    for (d, model, inflow), k in zip(budget, range(nd)):
        sr = clean(a4.salt[k, -1])
        sb = clean(a3.salt[k, -1])
        fresh = (sb - sr >= 1.0) & mask & bmask
        areas = []
        for x0, x1, y0, y1 in REGIONS.values():
            inside = (lon >= x0) & (lon <= x1) & (lat >= y0) & (lat <= y1)
            areas.append(np.sum(area[fresh & inside]) / 1e6)
        since = (f"{model - m1:6.2f} {inflow - i1:6.2f} {(model - m1) / (inflow - i1):5.2f}" if d > 1
                 else " " * 19)  # fmt: skip
        lines.append(f"   {d:3d} {model:6.2f} {inflow:7.2f}   {since}        " + "  ".join(f"{a:18.0f}" for a in areas))

    # 3. Seward line
    i = int(np.argmin(np.abs(lon[0] - SEWARD_LON)))
    js = np.where((lat[:, i] >= SEWARD_LAT[0]) & (lat[:, i] <= SEWARD_LAT[1]) & mask[:, i])[0]
    coast_lat = lat[js.max(), i]
    km = (coast_lat - lat[js, i]) * 111.2
    h = grd.h.values[js, i]
    cs = a4.Cs_rho.values
    hc = float(a4.hc)
    n = len(cs)
    s_r = (np.arange(n) - n + 0.5) / n
    z = np.array([h * (hc * s + h * c) / (hc + h) for s, c in zip(s_r, cs)])
    sections = {}
    for name, a in (("03a", a3), ("04a", a4)):
        s = clean(a.salt[:nd, :, js, i]).mean(0)
        u = clean(a.u[:nd, :, js, i - 1])
        u = 0.5 * (u + clean(a.u[:nd, :, js, i])) if i < a.sizes["xi_u"] else u
        sections[name] = (s, u.mean(0), u)
    fig, axs = plt.subplots(2, 3, figsize=(17, 9), constrained_layout=True)
    X = np.broadcast_to(km, z.shape)
    for col, (name, title) in enumerate((("03a", "03a"), ("04a", "04a"), (None, "04a - 03a"))):
        if name:
            s, u = sections[name][0], sections[name][1]
            kw_s, kw_u = {"cmap": "viridis", "vmin": 28, "vmax": 32.5}, {"cmap": "RdBu_r", "vmin": -0.4, "vmax": 0.4}
        else:
            s = sections["04a"][0] - sections["03a"][0]
            u = sections["04a"][1] - sections["03a"][1]
            kw_s, kw_u = {"cmap": "RdBu", "vmin": -2, "vmax": 2}, {"cmap": "RdBu_r", "vmin": -0.2, "vmax": 0.2}
        for ax, field, kw, what in ((axs[0, col], s, kw_s, "salinity"), (axs[1, col], u, kw_u, "east velocity [m/s]")):
            pc = ax.pcolormesh(X, z, field, shading="nearest", **kw)
            ax.set_ylim(-300, 0)
            ax.set_xlim(0, km.max())
            ax.set_title(f"Seward line 149.47W, {nd}-day mean {what}: {title}")
            ax.set_xlabel("km from the coast")
            fig.colorbar(pc, ax=ax)
    fig.savefig(run / "rivers_seward.png", dpi=80)
    plt.close(fig)
    near = km <= COAST_KM
    dz = np.diff(np.vstack([-h[None], 0.5 * (z[1:] + z[:-1]), np.zeros((1, len(h)))]), axis=0)
    dy = 1.0 / grd.pn.values[js, i]
    lines.append("")
    lines.append(f"3. Seward line ({SEWARD_LON}W, {len(js)} cells to {km.max():.0f} km): westward transport, "
                 f"inner {COAST_KM:.0f} km, Sv per day: 03a | 04a; inner-shelf surface S ({nd}-day mean)")  # fmt: skip
    for d in range(nd):
        t = [-np.nansum((sections[k][2][d] * dz * dy)[:, near]) / 1e6 for k in ("03a", "04a")]
        lines.append(f"   day {d + 1:2d}: {t[0]:6.3f} | {t[1]:6.3f}")
    for k in ("03a", "04a"):
        lines.append(f"   surface S, inner {COAST_KM:.0f} km, {k}: {np.nanmean(sections[k][0][-1, near]):.2f}")

    # 4. movie
    surf4 = xr.open_dataset(run / "croco_surf.nc", decode_times=False)
    surf3 = xr.open_dataset(base / "croco_surf.nc", decode_times=False)
    frames = run / "frames_rivers"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    nt = min(surf4.sizes["time"], surf3.sizes["time"])
    st = 5
    for k in range(nt):
        s = np.where(mask, clean(surf4.salt[k]), np.nan)
        d = np.where(mask & bmask, s - clean(surf3.salt[k]), np.nan)
        u = clean(surf4.u[k])
        v = clean(surf4.v[k])
        ur = np.full(s.shape, np.nan)
        vr = np.full(s.shape, np.nan)
        ur[:, 1:-1] = 0.5 * (u[:, :-1] + u[:, 1:])
        vr[1:-1, :] = 0.5 * (v[:-1, :] + v[1:, :])
        fig, axs = plt.subplots(1, 2, figsize=(16, 8), constrained_layout=True)
        pc = axs[0].pcolormesh(lon, lat, s, shading="auto", cmap=cm, vmin=20, vmax=32.5)
        axs[0].quiver(lon[::st, ::st], lat[::st, ::st], ur[::st, ::st], vr[::st, ::st], scale=12, width=0.0015)
        fig.colorbar(pc, ax=axs[0], shrink=0.7, label="surface salinity")
        pd_ = axs[1].pcolormesh(lon, lat, d, shading="auto", cmap="RdBu", vmin=-6, vmax=6)
        fig.colorbar(pd_, ax=axs[1], shrink=0.7, label="04a - 03a")
        for ax in axs:
            ax.contour(lon, lat, mask, [0.5], colors="k", linewidths=0.4)
            ax.set_aspect(1 / np.cos(np.deg2rad(58)))
        axs[0].set_title(f"04a surface salinity + currents, hour {k}")
        axs[1].set_title("surface salinity, 04a - 03a (red = fresher)")
        fig.savefig(frames / f"f{k:04d}.png", dpi=70)
        plt.close(fig)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", str(frames / "f%04d.png"),
                    "-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", str(run / "rivers_movie.mp4")],
                   check=True)  # fmt: skip
    # 5. against GLORYS, the whole run
    glo = Glorys(lon, lat)
    dates = [day_of(float(x)) for x in a4.scrum_time.values]
    picks = sorted({min(9, n_all - 1), min(19, n_all - 1), n_all - 1})
    shelf = (-156.0, -144.0, 56.0, 61.6)
    fig, axs = plt.subplots(len(picks), 3, figsize=(17, 5 * len(picks)), constrained_layout=True)
    axs = np.atleast_2d(axs)
    lines.append("")
    lines.append("5. surface salinity vs GLORYS, whole run: rms (shelf cells h < 200 m | all) and mean run - GLORYS")
    shelf_cells = mask & (grd.h.values < 200)
    for row, k in zip(axs, picks):
        sm = np.where(mask, clean(a4.salt[k, -1]), np.nan)
        sg = np.where(mask, glo.surface_salt(dates[k]), np.nan)
        for ax, field, title, kw in ((row[0], sg, "GLORYS", {"cmap": cm, "vmin": 20, "vmax": 32.5}),
                                     (row[1], sm, "04a", {"cmap": cm, "vmin": 20, "vmax": 32.5}),
                                     (row[2], sm - sg, "04a - GLORYS", {"cmap": "RdBu", "vmin": -6, "vmax": 6})):  # fmt: skip
            pc = ax.pcolormesh(lon, lat, field, shading="auto", **kw)
            ax.contour(lon, lat, mask, [0.5], colors="k", linewidths=0.4)
            ax.set_xlim(shelf[0], shelf[1])
            ax.set_ylim(shelf[2], shelf[3])
            ax.set_aspect(1 / np.cos(np.deg2rad(58.8)))
            ax.set_title(f"surface S, {dates[k]} (day {k + 1}): {title}")
            fig.colorbar(pc, ax=ax, shrink=0.7)
    fig.savefig(run / "rivers_glorys_maps.png", dpi=80)
    plt.close(fig)
    hov = {"04a": np.full((n_all, len(js)), np.nan), "GLORYS": np.full((n_all, len(js)), np.nan)}
    inner = {"04a": [], "03a": [], "GLORYS": []}
    west = []
    for k in range(n_all):
        sm = clean(a4.salt[k, -1])
        sg = glo.surface_salt(dates[k])
        d_ = sm - sg
        ok = shelf_cells & np.isfinite(d_)
        ok_all = mask & np.isfinite(d_)
        lines.append(f"   day {k + 1:2d} {dates[k]}: rms {np.sqrt(np.mean(d_[ok] ** 2)):5.2f} | "
                     f"{np.sqrt(np.mean(d_[ok_all] ** 2)):5.2f}, mean {np.mean(d_[ok_all]):+5.2f}")  # fmt: skip
        hov["04a"][k] = sm[js, i]
        hov["GLORYS"][k] = sg[js, i]
        inner["04a"].append(np.nanmean(sm[js, i][near]))
        inner["GLORYS"].append(np.nanmean(sg[js, i][near]))
        inner["03a"].append(np.nanmean(clean(a3.salt[k, -1])[js, i][near]) if k < nd else np.nan)
        u = clean(a4.u[k, :, js, i - 1])
        u = 0.5 * (u + clean(a4.u[k, :, js, i])) if i < a4.sizes["xi_u"] else u  # at rho, as in part 3
        west.append(-np.nansum((u * dz * dy)[:, near]) / 1e6)
    fig, axs = plt.subplots(2, 2, figsize=(16, 10), constrained_layout=True)
    for ax, key in zip(axs[0], ("04a", "GLORYS")):
        pc = ax.pcolormesh(km, np.arange(1, n_all + 1), hov[key], shading="nearest", cmap="viridis",
                           vmin=26, vmax=32.5)  # fmt: skip
        ax.set_xlim(0, 120)
        ax.set_xlabel("km from the coast")
        ax.set_ylabel("day of the run (Aug)")
        ax.set_title(f"Seward line surface salinity by day: {key}")
        fig.colorbar(pc, ax=ax)
    ax = axs[1, 0]
    for key, style in (("04a", "C0-"), ("03a", "C1--"), ("GLORYS", "k:")):
        ax.plot(np.arange(1, n_all + 1), inner[key], style, label=key)
    ax.set_title(f"Seward line, inner {COAST_KM:.0f} km mean surface salinity")
    ax.set_xlabel("day")
    ax.legend()
    ax = axs[1, 1]
    ax.plot(np.arange(1, n_all + 1), west, "C0-")
    ax.axhline(0, color="0.6", lw=0.8)
    ax.set_title(f"Seward line, westward transport inner {COAST_KM:.0f} km, 04a [Sv]")
    ax.set_xlabel("day")
    fig.savefig(run / "rivers_seward_days.png", dpi=80)
    plt.close(fig)
    lines.append(f"   Seward line inner {COAST_KM:.0f} km, surface S and westward transport per day (04a | 03a | GLORYS; Sv):")
    for k in range(n_all):
        lines.append(f"   day {k + 1:2d}: S {inner['04a'][k]:5.2f} | {inner['03a'][k]:5.2f} | "
                     f"{inner['GLORYS'][k]:5.2f}   transport {west[k]:6.3f}")  # fmt: skip

    (run / "analysis_rivers.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
