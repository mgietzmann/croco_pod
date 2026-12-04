"""Close-ups of river inlets for checking by eye: depth after croco-rivers, cut channels, carved cells,
river faces.

Per zoom: h of croco_grd_rivers.nc (land grey); cells that were land in the original grid and are water
now (channels) outlined yellow; water cells made deeper (carved) outlined magenta; each source's face as
a short red bar with a dot sized by flow and the flow in m3/s; the coastal cell of each source as a
white +.

Usage: python plot_inlets.py SOURCES_DIR [ORIGINAL_GRID]  -> SOURCES_DIR/inlets.png
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

ZOOMS = {
    "Susitna delta": (-150.95, -150.25, 61.10, 61.45),
    "Copper delta": (-145.6, -144.7, 60.15, 60.55),
    "Knik + Turnagain arms": (-150.3, -148.9, 60.85, 61.55),
    "west Cook Inlet": (-152.4, -151.4, 60.45, 61.05),
}


def main() -> None:
    src = Path(sys.argv[1]).resolve()
    orig = Path(sys.argv[2]) if len(sys.argv) > 2 else src.parent.parent / "00_grid_rest" / "croco_grd.nc"
    g = xr.open_dataset(src / "croco_grd_rivers.nc")
    g0 = xr.open_dataset(orig)
    lon, lat, h = g.lon_rho.values, g.lat_rho.values, g.h.values
    m = g.mask_rho.values > 0.5
    m0 = g0.mask_rho.values > 0.5
    channel = m & ~m0
    carved = m0 & (h > g0.h.values + 0.01)
    df = pd.read_csv(src / "sources.csv")
    fig, axs = plt.subplots(2, 2, figsize=(15, 13), constrained_layout=True)
    cm = plt.get_cmap("viridis_r").copy()
    cm.set_bad("0.55")
    for ax, (name, (x0, x1, y0, y1)) in zip(axs.flat, ZOOMS.items()):
        pc = ax.pcolormesh(lon, lat, np.where(m, h, np.nan), cmap=cm, vmin=-5, vmax=30, shading="nearest")
        for sel, color in ((channel, "yellow"), (carved, "magenta")):
            ax.contour(lon, lat, sel.astype(float), [0.5], colors=color, linewidths=1.2)
        sel = df.coast_lon.between(x0, x1) & df.coast_lat.between(y0, y1)
        for _, s in df[sel].iterrows():
            i, j = int(s.Isrc), int(s.Jsrc)
            if int(s.Dsrc) == 0:  # u-face between rho (j, i-1) and (j, i)
                a, b = (j, i - 1), (j, i)
                fx, fy = 0.5 * (lon[a] + lon[b]), lat[b]
                bar = ([fx, fx], [fy - 0.007, fy + 0.007])
            else:  # v-face between rho (j-1, i) and (j, i)
                a, b = (j - 1, i), (j, i)
                fx, fy = lon[b], 0.5 * (lat[a] + lat[b])
                bar = ([fx - 0.014, fx + 0.014], [fy, fy])
            ax.plot(*bar, "r-", lw=3)
            ax.plot(fx, fy, "o", ms=3 + 2.5 * np.sqrt(s.flow_m3s / 50), mfc="none", mec="red")
            ax.plot(s.coast_lon, s.coast_lat, "w+", ms=7)
            if s.flow_m3s >= 30:
                ax.annotate(f"{s.flow_m3s:.0f}", (fx, fy), fontsize=7, color="k", xytext=(3, 3),
                            textcoords="offset points")  # fmt: skip
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect(1 / np.cos(np.deg2rad(0.5 * (y0 + y1))))
        ax.set_title(f"{name}: h [m] (grey land); yellow = channel cut, magenta = carved, red = face", fontsize=10)
        fig.colorbar(pc, ax=ax, shrink=0.7)
    fig.savefig(src / "inlets.png", dpi=80)
    print(f"wrote {src / 'inlets.png'}")


if __name__ == "__main__":
    main()
