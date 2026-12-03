"""Cook Inlet exchange: why does the river water stay in the upper inlet?

Freshwater relative to one reference salinity S0 = 33 (as check_sources): content = sum V (1 - S/S0).

1. Box budgets. For each cross-inlet section (the Forelands, mid inlet at Kalgin Island, lower inlet),
   the box is all model water connected to the upper inlet north of that section's row. Per day:
   freshwater content (daily averages) minus the start (initial file), river inflow into the box so
   far (sources whose coastal cell is in it), and what has left through the section so far = inflow
   - change in content. Fluxes through the sections themselves are not used: the tide moves up to
   ~1.5e6 m3/s back and forth through the Forelands against ~4e3 m3/s of rivers, and averages of
   hourly or daily records over runs that hold no whole number of tidal cycles leave residuals of
   thousands of m3/s (checked: hourly volume change of the upper box matches the section flux, corr
   1.0, but 200-h means differ by the tidal residual).
2. Tidal currents at the Forelands: per day, the largest section-mean |vbar| and the largest single-
   cell |vbar|, 04a and the base (03a, no rivers or carve) over the days both have.

Usage: python cook_exchange.py RUN_DIR BASE_DIR SOURCES_DIR
Writes cook_exchange.txt and cook_exchange.png into RUN_DIR.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from check_sources import S0, _initial_file, layer_volume
from scipy import ndimage

SECTIONS = {  # name: (row j, first i, last i) of the main channel on the gulf grid
    "Forelands": (188, 63, 68),
    "mid inlet (Kalgin)": (173, 47, 66),
    "lower inlet": (155, 35, 69),
}
UPPER_CELL = (200, 80)  # upper Cook Inlet, off the Susitna


def clean(a):
    a = np.asarray(a, float)
    a[a < -900] = np.nan
    return a


def content(avg, zeta, salt, h, area, box):
    vol = layer_volume(avg, zeta, h, area)
    ok = box[None] & np.isfinite(salt) & (vol > 0)
    return float(np.where(ok, vol * (1 - salt / S0), 0.0).sum()) / 1e9


def main() -> None:
    run, base, src = (Path(a) for a in sys.argv[1:4])
    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    lon, lat, h = grd.lon_rho.values, grd.lat_rho.values, grd.h.values
    mask = grd.mask_rho.values > 0.5
    area = 1.0 / (grd.pm.values * grd.pn.values)
    avg = xr.open_dataset(run / "croco_avg.nc", decode_times=False)
    ini = xr.open_dataset(_initial_file(run), decode_times=False)
    df = pd.read_csv(src / "sources.csv")
    runoff = xr.open_dataset(src / "croco_runoff.nc", decode_times=False)
    nd = avg.sizes["time"]
    t0 = float(avg.scrum_time[0]) / 86400 - 0.5
    fine = t0 + np.arange(0, nd + 1e-9, 1 / 96)
    lines = [f"Cook Inlet exchange, {run}: {nd} daily averages; freshwater vs S0 = {S0:g}"]
    fig, axs = plt.subplots(2, 2, figsize=(16, 10), constrained_layout=True)

    # 1. box budgets
    boxes = {}
    lines.append("")
    lines.append("1. box budgets [km3]: change in freshwater content since the start | river inflow so far | "
                 "left through the section so far (= inflow - change), and the share of the inflow that left")  # fmt: skip
    for n, (name, (j, _, _)) in enumerate(SECTIONS.items()):
        north = mask.copy()
        north[: j + 1] = False
        labels, _ = ndimage.label(north)
        box = labels == labels[UPPER_CELL]
        boxes[name] = box
        inside = np.array([box[r.coast_j, r.coast_i] for r in df.itertuples()])
        q = runoff.Qbar.values[inside].sum(0)
        qf = np.interp(fine, runoff.qbar_time.values, q)
        acc = np.concatenate([[0], np.cumsum(0.5 * (qf[1:] + qf[:-1]) * 900.0)]) / 1e9
        start = content(avg, clean(ini.zeta[0]), clean(ini.salt[0]), h, area, box)
        change, inflow = [], []
        for k in range(nd):
            change.append(content(avg, clean(avg.zeta[k]), clean(avg.salt[k]), h, area, box) - start)
            inflow.append(float(np.interp(t0 + k + 0.5, fine, acc)))
        change, inflow = np.array(change), np.array(inflow)
        left = inflow - change
        lines.append(f"   north of {name} (row {j}, lat {lat[j, 0]:.2f}): {box.sum()} cells, "
                     f"{area[box].sum() / 1e6:.0f} km2, {inside.sum()} sources, {q.mean():.0f} m3/s mean; "
                     f"freshwater at the start {start:.2f} km3")  # fmt: skip
        for k in list(range(4, nd, 5)) + ([nd - 1] if (nd - 1) % 5 != 4 else []):
            lines.append(f"     day {k + 1:2d}: {change[k]:+6.2f} | {inflow[k]:6.2f} | {left[k]:6.2f}  "
                         f"({100 * left[k] / inflow[k]:3.0f} %)")  # fmt: skip
        for a, b in ((0, 9), (9, 19), (19, nd - 1)):
            if b <= a:
                continue
            rate_in = (inflow[b] - inflow[a]) / ((b - a) * 86400) * 1e9
            rate_out = (left[b] - left[a]) / ((b - a) * 86400) * 1e9
            lines.append(f"     days {a + 1:2d}-{b + 1:2d}: inflow {rate_in:6.0f} m3/s, leaving {rate_out:6.0f} m3/s")
        ax = axs[0, 0] if n == 0 else axs[0, 1]
        ax.plot(np.arange(1, nd + 1), inflow, f"C{n}--", label=f"{name}: river inflow so far")
        ax.plot(np.arange(1, nd + 1), change, f"C{n}-", label=f"{name}: freshwater content change")
    for ax in axs[0]:
        ax.set_xlabel("day")
        ax.set_ylabel("km3")
        ax.legend(fontsize=8)
    axs[0, 0].set_title("upper inlet (north of the Forelands): river water kept vs put in")
    axs[0, 1].set_title("larger boxes: north of mid inlet and of the lower inlet")

    # 2. tidal currents at the Forelands
    his = xr.open_dataset(run / "croco_his.nc", decode_times=False)
    his3 = xr.open_dataset(base / "croco_his.nc", decode_times=False)
    j, i0, i1 = SECTIONS["Forelands"]
    ii = np.arange(i0, i1 + 1)
    lines.append("")
    lines.append("2. Forelands tidal currents per day: max section-mean |vbar| / max single-cell |vbar| [m/s]")
    t_ref = his.scrum_time.values[0]
    for name, ds in (("04a", his), ("base", his3)):
        tt = (ds.scrum_time.values - t_ref) / 86400
        vb = clean(ds.vbar[:, j, ii])
        sec = np.abs(np.nanmean(vb, axis=1))
        cell = np.nanmax(np.abs(vb), axis=1)
        days = int(min(nd, np.floor(tt[-1])))
        row = [f"{sec[(tt >= k) & (tt < k + 1)].max():.2f}/{cell[(tt >= k) & (tt < k + 1)].max():.2f}"
               for k in range(days)]  # fmt: skip
        for a in range(0, days, 10):
            lines.append(f"   {name:4s} days {a + 1:2d}-{min(a + 10, days):2d}: " + " ".join(row[a : a + 10]))
        axs[1, 0].plot(tt, np.nanmean(vb, axis=1), lw=0.6, label=name)
    axs[1, 0].set_title("Forelands, section-mean depth-mean v [m/s] (+ north)")
    axs[1, 0].set_xlabel("day")
    axs[1, 0].legend()

    ax = axs[1, 1]
    shade = np.where(mask, 0.0, np.nan)
    for n, box in enumerate(boxes.values()):
        shade = np.where(box, len(boxes) - n, shade)
    ax.pcolormesh(lon, lat, shade, cmap="Blues", vmin=-0.5, vmax=len(boxes) + 0.5, shading="auto")
    for n, (name, (jj, a, b)) in enumerate(SECTIONS.items()):
        ax.plot(lon[jj, a : b + 1], 0.5 * (lat[jj, a : b + 1] + lat[jj + 1, a : b + 1]), f"C{n}-", lw=3, label=name)
    ax.set_xlim(-154.5, -149.0)
    ax.set_ylim(58.8, 61.6)
    ax.set_aspect(1 / np.cos(np.deg2rad(60.2)))
    ax.legend(fontsize=8)
    ax.set_title("sections and nested boxes (darker = farther up-inlet)")
    fig.savefig(run / "cook_exchange.png", dpi=80)
    (run / "cook_exchange.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
