"""04a river face-sign check: does each source freshen its own channel?

1. Surface salinity at each source's channel head (the cell its face feeds) and coastal cell, at the
   first and last hourly surface record, next to the ambient (median surface salinity of water cells
   2-4 cells from the coastal cell, outside the channel, at the start). A source is flagged when its
   head cell ends no fresher than 1 below ambient: a backwards face (water drawn out) or a dead source.
2. Freshwater budget (freshwater_budget): freshwater content F = sum(V) - sum(V S) / S0 with one
   reference salinity S0 = 33 for every cell, so mixing and moving salt around cannot change it
   (a reference that varies from cell to cell, e.g. the base run's salinity, counts salt moved between
   cells as freshwater: it gave 1.24-1.34 x the inflow on 04a's days 2-10, 0.96 with S0). Added
   freshwater on each daily average = (F_run - F_base) - the same at the start (initial files:
   removes the fixed offset of the run's extra channel and carved water), against the inflow
   accumulated to the middle of that day. Day 1 also holds the spin-up of the run's new geometry
   (channels, carved flats settling; 1-day runs: model / inflow 0.77 / 0.56 km3 with channels only,
   0.93 with some carving, 1.00 with the Knik carve), so the clean measure is the change after day 1.
3. Surface salinity maps of the first day (hours 0, 4, 8, 12, 18, 24) for three zooms, and the
   run-minus-base surface salinity at the last hour.

Usage: python check_sources.py RUN_DIR BASE_DIR [SOURCES_DIR]
  RUN_DIR: 04a run folder (croco_surf.nc, croco_avg.nc), BASE_DIR: 03a folder, SOURCES_DIR:
  croco-rivers output (default sources_2022-08 next to this script).
Writes check_sources.txt, check_sources_<zoom>.png into RUN_DIR.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

HERE = Path(__file__).resolve().parent
ZOOMS = {
    "copper": (-146.6, -144.0, 59.9, 60.8),
    "upper_cook": (-152.2, -149.0, 60.3, 61.7),
    "pws": (-148.8, -145.8, 59.9, 61.3),
}
HOURS = [0, 4, 8, 12, 18, 24]


def layer_volume(avg, zeta, h, area):
    """Cell volumes (z, y, x) for Vtransform 2."""
    hc = float(avg.hc)
    cs_w = avg.Cs_w.values
    n = len(cs_w) - 1
    s_w = (np.arange(n + 1) - n) / n
    zw = np.array([zeta + (zeta + h) * (hc * s + h * c) / (hc + h) for s, c in zip(s_w, cs_w)])
    return np.diff(zw, axis=0) * area


S0 = 33.0  # reference salinity of the freshwater budget


def _clean(a):
    a = np.asarray(a, float)
    a[a < -900] = np.nan
    return a


def _content(ds, k, zeta, salt, h, area, mask):
    """Freshwater content sum(V) - sum(V S) / S0 [m3] of one record (dry cells, NaN salt, skipped)."""
    vol = layer_volume(ds, zeta, h, area)
    ok = mask[None] & np.isfinite(salt) & (vol > 0)
    return float(np.where(ok, vol * (1.0 - salt / S0), 0.0).sum())


def _initial_file(run: Path) -> Path:
    lines = (run / "croco.in").read_text().splitlines()
    k = next(n for n, line in enumerate(lines) if line.strip().startswith("initial:"))
    return (run / lines[k + 2].split()[0]).resolve()


def freshwater_budget(run: Path, base: Path, src: Path):
    """[(day, model km3, inflow km3)] per daily average: freshwater added by the run over the base,
    for the days both runs have (a longer run stops at the base's last day)."""
    a4 = xr.open_dataset(run / "croco_avg.nc", decode_times=False)
    a3 = xr.open_dataset(base / "croco_avg.nc", decode_times=False)
    grids = {}
    for name, a in (("run", a4), ("base", a3)):
        grids[name] = (a.h.values, 1.0 / (a.pm.values * a.pn.values), a.mask_rho.values > 0.5)
    start = 0.0
    for name, a, path in (("run", a4, _initial_file(run)), ("base", a3, _initial_file(base))):
        ini = xr.open_dataset(path, decode_times=False)
        sign = 1.0 if name == "run" else -1.0
        start += sign * _content(a, 0, _clean(ini.zeta[0]), _clean(ini.salt[0]), *grids[name])
    runoff = xr.open_dataset(src / "croco_runoff.nc", decode_times=False)
    q = runoff.Qbar.values.sum(0)
    tq = runoff.qbar_time.values
    t0 = float(a4.scrum_time[0]) / 86400.0 - 0.5  # start of day 1, days since 1900
    nd = a4.sizes["time"]
    fine = t0 + np.arange(0, nd + 1e-9, 1 / 96)
    qf = np.interp(fine, tq, q)
    acc = np.concatenate([[0], np.cumsum(0.5 * (qf[1:] + qf[:-1]) * 900.0)])
    out = []
    for d in range(nd):
        gap = abs(a3.scrum_time.values - float(a4.scrum_time[d]))
        k = int(np.argmin(gap))
        if gap[k] > 3600.0:  # the base run has no average for this day: stop (no pairing across days)
            break
        f = _content(a4, d, _clean(a4.zeta[d]), _clean(a4.salt[d]), *grids["run"])
        f -= _content(a3, k, _clean(a3.zeta[k]), _clean(a3.salt[k]), *grids["base"])
        out.append((d + 1, (f - start) / 1e9, float(np.interp(t0 + d + 0.5, fine, acc)) / 1e9))
    return out


def ambient(s0, wet, j, i, chan):
    ring = np.zeros_like(wet)
    ring[max(j - 4, 0) : j + 5, max(i - 4, 0) : i + 5] = True
    ring[max(j - 1, 0) : j + 2, max(i - 1, 0) : i + 2] = False
    ring &= wet & ~chan
    return float(np.nanmedian(s0[ring])) if np.isfinite(s0[ring]).any() else np.nan


def main() -> None:
    run, base = Path(sys.argv[1]), Path(sys.argv[2])
    src = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "sources_2022-08c"
    df = pd.read_csv(src / "sources.csv")
    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    mask = grd.mask_rho.values > 0.5
    surf = xr.open_dataset(run / "croco_surf.nc", decode_times=False)
    s = surf.salt.values.astype(float)
    s[s < -1] = np.nan  # dry cells (WET_DRY) are written as -999
    nt = s.shape[0]
    lines = []

    # 1. per-source freshening
    base_grd_mask = xr.open_dataset(base / "croco_avg.nc").mask_rho.values > 0.5
    chan = mask & ~base_grd_mask
    rows = []
    for r in df.itertuples():
        hj, hi, cj, ci = int(r.head_j), int(r.head_i), int(r.coast_j), int(r.coast_i)
        amb = ambient(s[0], mask, cj, ci, chan)
        rows.append(
            (r.rank, r.source_id, r.name, r.flow_m3s, int(r.channel_cells), amb,
             s[0, hj, hi], s[-1, hj, hi], s[0, cj, ci], s[-1, cj, ci])
        )  # fmt: skip
    res = pd.DataFrame(
        rows,
        columns=["rank", "source_id", "name", "flow", "chan", "ambient",
                 "head_t0", "head_end", "coast_t0", "coast_end"],
    )  # fmt: skip
    res["flag"] = ~(res.head_end < res.ambient - 1.0)
    lines.append(f"surface records: {nt} (hours 0..{nt - 1})")
    lines.append(f"sources: {len(res)}; flagged (head not >= 1 fresher than ambient): {res.flag.sum()}")
    lines.append("rank source               name                flow  chan  ambient  head t0->end   coast t0->end  flag")
    for r in res.itertuples():
        lines.append(
            f"{r.rank:4d} {r.source_id:20s} {str(r.name)[:18]:18s} {r.flow:7.1f} {r.chan:4d} {r.ambient:7.2f}"
            f"  {r.head_t0:6.2f}->{r.head_end:6.2f}  {r.coast_t0:6.2f}->{r.coast_end:6.2f}  {'FLAG' if r.flag else ''}"
        )
    # 2. budget
    lines.append("")
    lines.append(f"freshwater added (one reference salinity S0 = {S0:g}), daily averages: model | inflow "
                 "accumulated to mid-day | ratio; since day 1 (after the geometry spin-up): model | inflow | ratio")  # fmt: skip
    budget = freshwater_budget(run, base, src)
    m1, i1 = budget[0][1], budget[0][2]
    for d, model, inflow in budget:
        since = (f"  since day 1: {model - m1:7.3f} | {inflow - i1:7.3f} km3 | {(model - m1) / (inflow - i1):.2f}"
                 if d > 1 else "")  # fmt: skip
        lines.append(f"  day {d:2d}: {model:7.3f} | {inflow:7.3f} km3 | {model / inflow:.2f}{since}")
    # coastal cells that dry, and ponding at the heads (sea level above the base's coast mean)
    z = surf.zeta.values.astype(float)
    z[z < -900] = np.nan
    zb = xr.open_dataset(base / "croco_surf.nc", decode_times=False).zeta.values[:nt].astype(float)
    zb[zb < -900] = np.nan
    wet_h = np.array([np.isfinite(z[:, r.coast_j, r.coast_i]).sum() for r in df.itertuples()])
    pond = np.array([np.nanmax(z[:, r.head_j, r.head_i]) for r in df.itertuples()])
    lines.append(f"coastal cells dry some hours: {(wet_h < nt).sum()} sources "
                 f"({df.flow_m3s[wet_h < nt].sum():.0f} m3/s), dry >= half the time: {(wet_h < nt / 2).sum()} "
                 f"({df.flow_m3s[wet_h < nt / 2].sum():.0f} m3/s)")  # fmt: skip
    lines.append(f"head sea level max: median {np.median(pond):.2f} m, > 2.5 m: "
                 f"{', '.join(f'{n} {v:.2f}' for n, v in zip(df.name, pond) if v > 2.5) or 'none'}")  # fmt: skip
    # 3. maps
    lon, lat = grd.lon_rho.values, grd.lat_rho.values
    s_base_surf = xr.open_dataset(base / "croco_surf.nc", decode_times=False).salt.values.astype(float)
    s_base_surf[s_base_surf < -1] = np.nan
    cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad("0.75")
    for name, (x0, x1, y0, y1) in ZOOMS.items():
        fig, axs = plt.subplots(2, 4, figsize=(18, 8), constrained_layout=True)
        sel = (df.coast_lon.between(x0, x1)) & (df.coast_lat.between(y0, y1))
        for ax, hr in zip(axs.flat, [*HOURS, None]):
            if hr is None:
                d = np.where(mask & base_grd_mask, s[-1] - s_base_surf[nt - 1], np.nan)
                pc = ax.pcolormesh(lon, lat, d, cmap="RdBu", vmin=-5, vmax=5, shading="auto")
                ax.set_title(f"S run - base, hour {nt - 1}")
            else:
                hr = min(hr, nt - 1)
                pc = ax.pcolormesh(lon, lat, np.where(mask, s[hr], np.nan), cmap=cmap,
                                   vmin=15, vmax=32, shading="auto")  # fmt: skip
                ax.set_title(f"surface S, hour {hr}")
            ax.plot(df.coast_lon[sel], df.coast_lat[sel], "w+", ms=6)
            ax.plot(df.head_lon[sel], df.head_lat[sel], "r.", ms=4)
            ax.contour(lon, lat, mask, [0.5], colors="k", linewidths=0.5)
            ax.set_xlim(x0, x1)
            ax.set_ylim(y0, y1)
            ax.set_aspect(1 / np.cos(np.deg2rad(0.5 * (y0 + y1))))
            fig.colorbar(pc, ax=ax, shrink=0.8)
        fig.suptitle(f"{name}: + coastal cell, red dot channel head, grey = dry or land")
        fig.savefig(run / f"check_sources_{name}.png", dpi=90)
        plt.close(fig)
    (run / "check_sources.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:3]))
    print("\n".join(l for l in lines[3:] if l.endswith("FLAG")))
    k = next(n for n, line in enumerate(lines) if line.startswith("freshwater added"))
    print("\n".join(lines[k:]))


if __name__ == "__main__":
    main()
