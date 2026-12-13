"""Where is the sea floor within 200 m of the surface? Map of the shelf (h <= 200 m) on the 2 km grid.

Model bathymetry h (smoothed, as the model sees it) and the unsmoothed hraw of the grid file for comparison.
Usage: python shelf_map.py -> shelf_map.png, shelf_map.txt
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
GRID = HERE.parent / "00_grid_rest/croco_grd.nc"
SHELF = 200.0

with netCDF4.Dataset(GRID) as g:
    g.set_auto_mask(False)
    lat, lon, h, hraw = g["lat_rho"][:], g["lon_rho"][:], g["h"][:], g["hraw"][:]
    mask, pm, pn = g["mask_rho"][:] > 0, g["pm"][:], g["pn"][:]
area = 1e-6 / (pm * pn)  # km2
water = mask
L = [f"Grid {GRID.name}: water cells {water.sum()}, {area[water].sum():,.0f} km2"]
for name, d in (("h (model, smoothed)", h), ("hraw (unsmoothed)", hraw)):
    s = water & (d <= SHELF)
    L.append(f"{name}: depth <= {SHELF:.0f} m on {s.sum()} cells, {area[s].sum():,.0f} km2 "
             f"({100 * area[s].sum() / area[water].sum():.0f} % of the water)")
    for a, b in ((0, 50), (50, 100), (100, 150), (150, 200)):
        m = water & (d > a) & (d <= b) if a else water & (d <= b)
        L.append(f"    {a:3d}-{b:3d} m: {area[m].sum():8,.0f} km2")
text = "\n".join(L)
(HERE / "shelf_map.txt").write_text(text + "\n")
print(text)

fig, ax = plt.subplots(figsize=(10, 9), constrained_layout=True)
ax.set_facecolor("0.75")
deep = np.where(water & (h > SHELF), 1.0, np.nan)
ax.pcolormesh(lon, lat, deep, cmap="Blues", vmin=0, vmax=1.6, shading="auto")
shelf = np.where(water & (h <= SHELF), h, np.nan)
pc = ax.pcolormesh(lon, lat, shelf, cmap="viridis_r", vmin=0, vmax=SHELF, shading="auto")
ax.contour(lon, lat, np.where(water, h, np.nan), [50, 100, 150], colors="w", linewidths=0.4)
ax.contour(lon, lat, np.where(water, h, np.nan), [SHELF], colors="k", linewidths=1.2)
ax.contour(lon, lat, np.where(water, hraw, np.nan), [SHELF], colors="r", linewidths=0.6, linestyles="--")
ax.set_xlim(lon.min(), lon.max())
ax.set_ylim(lat.min(), lat.max())
ax.set_aspect(1 / np.cos(np.radians(lat.mean())))
fig.colorbar(pc, ax=ax, shrink=0.7, label="depth [m] (sea floor within 200 m of the surface)")
ax.set_title("Where the sea floor is within 200 m of the surface (2 km model grid)\n"
             "Colour: h ≤ 200 m; blue: deeper; black: 200 m (model h); red dashed: 200 m (unsmoothed hraw); "
             "white: 50/100/150 m", fontsize=9)
fig.savefig(HERE / "shelf_map.png", dpi=100)
