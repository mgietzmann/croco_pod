"""Cook Inlet, run against run and GLORYS, over the days the runs share (e.g. 04a vs 04c).

1. Surface salinity (daily averages) at fixed spots up the inlet, per day, for each run and GLORYS.
2. Freshwater content (S0 = 33) of the water north of the Forelands, of mid inlet and of the lower
   inlet (boxes as cook_exchange.py), per day, each run and GLORYS (3D, to the model depth).
3. Day-N maps of surface salinity: each run, GLORYS, and run - GLORYS (compare_cook.png).

Usage: python compare_cook.py SOURCES_DIR NAME=RUN_DIR [NAME=RUN_DIR ...]
  e.g. python compare_cook.py sources_2022-08c 04a=04a_rivers 04c=04c_forelands
Writes compare_cook.txt and compare_cook.png into the last RUN_DIR.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr
from analyze_rivers import GLORYS, Glorys, clean, day_of
from check_sources import S0, layer_volume
from scipy import ndimage
from scipy.interpolate import RegularGridInterpolator

SPOTS = {
    "upper inlet": (61.10, -150.3),
    "Forelands": (60.75, -151.5),
    "Nikiski": (60.70, -151.5),
    "Kalgin": (60.40, -152.0),
    "west side (Kamishak)": (59.70, -153.2),
    "Kachemak mouth": (59.55, -151.9),
}
BOXES = {"Forelands": 188, "mid inlet": 173, "lower inlet": 155}
UPPER_CELL = (200, 80)


def nearest(lat, lon, mask, la, lo):
    d = np.where(mask, (lat - la) ** 2 + ((lon - lo) * np.cos(np.deg2rad(la))) ** 2, 9)
    return np.unravel_index(d.argmin(), d.shape)


def glorys_content(ds, date, lat, lon, h, area, box):
    sub = ds.sel(latitude=slice(58.5, 61.8), longitude=slice(-155, -148.5))
    k = int(np.where(sub.time.values.astype("datetime64[D]") == date)[0][0])
    dep = sub.depth.values
    edges = np.concatenate([[0], 0.5 * (dep[1:] + dep[:-1]), [1e4]])
    pts = np.column_stack([lat[box], lon[box]])
    hb, ab = np.maximum(h[box], 0.1), area[box]
    total, prev = 0.0, None
    for lev in range(len(dep)):
        thick = np.clip(hb - edges[lev], 0, edges[lev + 1] - edges[lev])
        if thick.max() == 0:
            break
        s = sub.so[k, lev].values.astype(float)
        if np.isnan(s).all():
            sv = prev
        else:
            _, (jj, ii) = ndimage.distance_transform_edt(np.isnan(s), return_indices=True)
            sv = RegularGridInterpolator((sub.latitude.values, sub.longitude.values), s[jj, ii],
                                         bounds_error=False)(pts)  # fmt: skip
            if prev is not None:
                sv = np.where(np.isnan(sv), prev, sv)
        prev = sv
        total += np.nansum(ab * thick * (1 - sv / S0))
    return total / 1e9


def main() -> None:
    src = Path(sys.argv[1])
    runs = dict(a.split("=", 1) for a in sys.argv[2:])
    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    lon, lat, h = grd.lon_rho.values, grd.lat_rho.values, grd.h.values
    mask = grd.mask_rho.values > 0.5
    area = 1.0 / (grd.pm.values * grd.pn.values)
    avgs = {n: xr.open_dataset(Path(r) / "croco_avg.nc", decode_times=False) for n, r in runs.items()}
    nd = min(a.sizes["time"] for a in avgs.values())
    first = next(iter(avgs.values()))
    dates = [day_of(float(first.scrum_time[k])) for k in range(nd)]
    glo = Glorys(lon, lat)
    gds = xr.open_dataset(GLORYS)
    lines = [f"Cook Inlet: {', '.join(f'{n} = {r}' for n, r in runs.items())}; {nd} days"]
    lines.append("1. surface salinity, " + " | ".join([*runs, "GLORYS"]))
    cells = {s: nearest(lat, lon, mask, *ll) for s, ll in SPOTS.items()}
    gsurf = [glo.surface_salt(d) for d in dates]
    for spot, (j, i) in cells.items():
        row = []
        for k in sorted({0, min(4, nd - 1), nd - 1}):
            vals = [clean(a.salt[k, -1, j, i]) for a in avgs.values()]
            row.append(f"d{k + 1}: " + " / ".join(f"{float(v):5.1f}" for v in vals) + f" / {gsurf[k][j, i]:5.1f}")
        lines.append(f"   {spot:22s} " + "   ".join(row))
    lines.append("")
    lines.append("2. freshwater content [km3] in the boxes, days 1 / 5 / last: " + " | ".join([*runs, "GLORYS"]))
    boxes = {}
    for name, j in BOXES.items():
        north = mask.copy()
        north[: j + 1] = False
        labels, _ = ndimage.label(north)
        boxes[name] = labels == labels[UPPER_CELL]
    for name, box in boxes.items():
        parts = []
        for k in sorted({0, min(4, nd - 1), nd - 1}):
            vals = []
            for a in avgs.values():
                vol = np.nan_to_num(layer_volume(a, clean(a.zeta[k]), h, area))
                s = clean(a.salt[k])
                ok = box[None] & np.isfinite(s) & (vol > 0)
                vals.append(float(np.where(ok, vol * (1 - s / S0), 0).sum()) / 1e9)
            vals.append(glorys_content(gds, dates[k], lat, lon, h, area, box))
            parts.append(f"d{k + 1}: " + " / ".join(f"{v:6.2f}" for v in vals))
        lines.append(f"   north of {name:12s} " + "   ".join(parts))
    cm = plt.get_cmap("viridis").copy()
    cm.set_bad("0.85")
    ncol = len(runs) + 1 + len(runs)
    fig, axs = plt.subplots(1, ncol, figsize=(5.2 * ncol, 6.5), constrained_layout=True)
    k = nd - 1
    fields = [(f"{n} day {k + 1}", np.where(mask, clean(a.salt[k, -1]), np.nan), cm, 15, 32) for n, a in avgs.items()]
    fields.append((f"GLORYS {dates[k]}", np.where(mask, gsurf[k], np.nan), cm, 15, 32))
    fields += [(f"{n} - GLORYS", np.where(mask, clean(a.salt[k, -1]) - gsurf[k], np.nan), "RdBu", -6, 6)
               for n, a in avgs.items()]  # fmt: skip
    for ax, (title, f, cmap, lo_, hi_) in zip(axs, fields):
        pc = ax.pcolormesh(lon, lat, f, shading="auto", cmap=cmap, vmin=lo_, vmax=hi_)
        ax.contour(lon, lat, mask, [0.5], colors="k", linewidths=0.4)
        for s, (j, i) in cells.items():
            ax.plot(lon[j, i], lat[j, i], "k+", ms=6)
        ax.set_xlim(-154.5, -149.0)
        ax.set_ylim(58.8, 61.6)
        ax.set_aspect(1 / np.cos(np.deg2rad(60.2)))
        ax.set_title(f"surface S: {title}", fontsize=9)
        fig.colorbar(pc, ax=ax, shrink=0.6)
    out = Path(list(runs.values())[-1])
    fig.savefig(out / "compare_cook.png", dpi=75)
    (out / "compare_cook.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
