"""Picture of the Knik Arm problem: 4 km model depth vs the 46 m source bathymetry.

Panels: (a) source bathymetry (data/bathymetry/gulf_of_alaska/bathy.nc, elevation vs mean sea level)
with the model cell outlines; (b) model h (croco_grd.nc) with the river sources and the shortest
path from the Knik's coastal cell to the first always-wet cell >= 2 m deep; (c) hours wet out of 240
in 03a; (d) along that path: model bed vs the source bathymetry inside each cell (deepest point =
the channel, median = the typical flat).

Usage: python knik_bathy.py   -> knik_bathy.png
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from scipy.spatial import cKDTree

from alligator import rivers as rv

HERE = Path(__file__).resolve().parent
GRID = HERE.parent / "00_grid_rest" / "croco_grd.nc"
BATHY = HERE.parents[2] / "data" / "bathymetry" / "gulf_of_alaska" / "bathy.nc"
SURF = HERE.parent / "03_atmosphere" / "03a_atmosphere" / "croco_surf.nc"
SOURCES = HERE / "sources_2022-08b" / "sources.csv"
BOX = (-150.45, -149.0, 60.95, 61.6)
KNIK = (208, 94)


def main() -> None:
    lon, lat, mask, h = rv._read_grid(GRID)
    wet = rv._always_wet(SURF, mask, h, 2.0)
    path, target = rv._nearest_wet(KNIK, mask, wet, h, 40)
    path = [*path, target]
    z = xr.open_dataset(SURF, decode_times=False).zeta.values
    wet_hours = np.where(mask, (z > -900).sum(0), np.nan)
    b = xr.open_dataset(BATHY).elevation.sel(lon=slice(BOX[0] - 0.05, BOX[1] + 0.05),
                                             lat=slice(BOX[2] - 0.05, BOX[3] + 0.05))  # fmt: skip
    blon, blat = np.meshgrid(b.lon.values, b.lat.values)
    belev = b.values
    # assign every source point to its nearest model rho point (scaled lon)
    c = np.cos(np.deg2rad(61.2))
    sel = (lon > BOX[0] - 0.2) & (lon < BOX[1] + 0.2) & (lat > BOX[2] - 0.2) & (lat < BOX[3] + 0.2)
    jj, ii = np.nonzero(sel)
    tree = cKDTree(np.c_[lon[sel] * c, lat[sel]])
    _, k = tree.query(np.c_[blon.ravel() * c, blat.ravel()])
    owner = {(jj[n], ii[n]): [] for n in range(len(jj))}
    flat_e = belev.ravel()
    for n in np.unique(k):
        owner[(jj[n], ii[n])] = flat_e[k == n]
    src = pd.read_csv(SOURCES)

    fig = plt.figure(figsize=(17, 11), constrained_layout=True)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1])
    axa, axb, axc = (fig.add_subplot(gs[0, n]) for n in range(3))
    axd = fig.add_subplot(gs[1, :])
    norm = dict(cmap="terrain", vmin=-30, vmax=30)
    pa = axa.pcolormesh(blon[::3, ::3], blat[::3, ::3], belev[::3, ::3], shading="auto", **norm)
    axa.set_title("(a) source bathymetry, 46 m (elevation vs MSL)\nlines: 4 km model cells")
    elev_model = np.where(mask, -h, np.nan)
    pb = axb.pcolormesh(lon, lat, elev_model, shading="auto", **norm)
    axb.set_title("(b) model bed, 4 km (−h); land white\n+ sources, path Knik → first wet ≥ 2 m cell")
    pc = axc.pcolormesh(lon, lat, wet_hours, shading="auto", cmap="viridis", vmin=0, vmax=240)
    axc.set_title("(c) hours wet out of 240 in 03a")
    lon_psi = 0.25 * (lon[:-1, :-1] + lon[1:, :-1] + lon[:-1, 1:] + lon[1:, 1:])
    lat_psi = 0.25 * (lat[:-1, :-1] + lat[1:, :-1] + lat[:-1, 1:] + lat[1:, 1:])
    for ax in (axa, axb, axc):
        ax.plot(lon_psi, lat_psi, color="k", lw=0.15)
        ax.plot(lon_psi.T, lat_psi.T, color="k", lw=0.15)
        ax.contour(lon, lat, mask, [0.5], colors="k", linewidths=1.0)
        px = [lon[p] for p in path]
        py = [lat[p] for p in path]
        ax.plot(px, py, "r.-", lw=1.5, ms=5)
        ax.plot(px[0], py[0], "r*", ms=14)
        ax.plot(px[-1], py[-1], "rs", ms=8, mfc="none")
        ax.scatter(src.coast_lon, src.coast_lat, s=20 + src.flow_m3s / 5, facecolor="none",
                   edgecolor="m", lw=1.2)  # fmt: skip
        ax.set_xlim(BOX[0], BOX[1])
        ax.set_ylim(BOX[2], BOX[3])
        ax.set_aspect(1 / c)
    axb.annotate("Knik + Matanuska\ncoastal cell", (lon[KNIK], lat[KNIK]), xytext=(15, 15),
                 textcoords="offset points", color="r", fontsize=9)  # fmt: skip
    fig.colorbar(pa, ax=[axa, axb], shrink=0.6, label="elevation vs mean sea level [m] (− = under water)")
    fig.colorbar(pc, ax=axc, shrink=0.6, label="hours wet")

    x = np.arange(len(path))
    model = [-h[p] for p in path]
    deep = [np.nanmin(owner[p]) if len(owner[p]) else np.nan for p in path]
    med = [np.nanmedian(owner[p]) if len(owner[p]) else np.nan for p in path]
    wetfrac = [np.nanmean(owner[p] < 0) if len(owner[p]) else np.nan for p in path]
    axd.fill_between(x, deep, med, color="tab:blue", alpha=0.2, label="source: between deepest point and median")
    axd.plot(x, deep, "b.-", label="source: deepest point in the cell (the channel)")
    axd.plot(x, med, "c.-", label="source: median of the cell (the flat)")
    hraw = xr.open_dataset(GRID).hraw.values
    hraw = hraw[0] if hraw.ndim == 3 else hraw
    axd.step(x, [-hraw[p] for p in path], "--", color="tab:orange", where="mid", lw=1.5,
             label="model raw −hraw (cell average, land capped at +20 m; before smoothing)")  # fmt: skip
    axd.step(x, model, "k-", where="mid", lw=2, label="model bed −h (4 km, smoothed)")
    axd.axhline(0, color="gray", lw=0.8)
    axd.axhline(-2, color="gray", lw=0.8, ls=":")
    axd.text(len(path) - 1, -2.3, "2 m deep (channel_min_depth)", ha="right", va="top", fontsize=8)
    for n, f in enumerate(wetfrac):
        axd.text(n, 12, f"{100 * f:.0f}%", ha="center", fontsize=7)
    axd.text(-0.5, 14, "share of the cell below MSL in the source:", fontsize=8)
    axd.set_xticks(x, [f"{p[0]},{p[1]}" for p in path], rotation=45, fontsize=8)
    axd.set_xlabel("model cells (j,i) along the path, Knik's coastal cell (left) → first always-wet ≥ 2 m cell (right)")
    axd.set_ylabel("elevation vs MSL [m]")
    axd.set_ylim(-40, 16)
    axd.legend(loc="lower left", fontsize=8)
    axd.set_title("(d) along the path: the 4 km bed vs what's inside each cell (channel 10-60 m deep; the cell average includes banks and flats)")
    fig.suptitle("Upper Knik Arm: the river ends at a 4 km cell 1.7 m above mean sea level, 60 km of flats from deep water")
    fig.savefig(HERE / "knik_bathy.png", dpi=110)
    for p, m_, d_, md in zip(path, model, deep, med):
        print(p, f"model {m_:6.2f}  source deepest {d_:7.2f}  median {md:6.2f}")


if __name__ == "__main__":
    main()
