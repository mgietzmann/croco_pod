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

Usage: python analyze_rivers.py RUN_DIR BASE_DIR SOURCES_DIR
Writes analysis_rivers.txt, rivers_maps.png, rivers_seward.png, rivers_movie.mp4 into RUN_DIR.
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


def main() -> None:
    run, base, src = (Path(a) for a in sys.argv[1:4])
    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    lon, lat = grd.lon_rho.values, grd.lat_rho.values
    mask = grd.mask_rho.values > 0.5
    area = 1.0 / (grd.pm.values * grd.pn.values)
    a4 = xr.open_dataset(run / "croco_avg.nc", decode_times=False)
    a3 = xr.open_dataset(base / "croco_avg.nc", decode_times=False)
    bmask = a3.mask_rho.values > 0.5
    nd = a4.sizes["time"]
    lines = [f"04a vs 03a, {nd} daily averages"]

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
    budget = freshwater_budget(run, base, src)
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
        s = clean(a.salt[:, :, js, i]).mean(0)
        u = clean(a.u[:, :, js, i - 1])
        u = 0.5 * (u + clean(a.u[:, :, js, i])) if i < a.sizes["xi_u"] else u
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
            ax.set_title(f"Seward line 149.47W, 10-day mean {what}: {title}")
            ax.set_xlabel("km from the coast")
            fig.colorbar(pc, ax=ax)
    fig.savefig(run / "rivers_seward.png", dpi=80)
    plt.close(fig)
    near = km <= COAST_KM
    dz = np.diff(np.vstack([-h[None], 0.5 * (z[1:] + z[:-1]), np.zeros((1, len(h)))]), axis=0)
    dy = 1.0 / grd.pn.values[js, i]
    lines.append("")
    lines.append(f"3. Seward line ({SEWARD_LON}W, {len(js)} cells to {km.max():.0f} km): westward transport, "
                 f"inner {COAST_KM:.0f} km, Sv per day: 03a | 04a; inner-shelf surface S (10-day mean)")  # fmt: skip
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
    (run / "analysis_rivers.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
