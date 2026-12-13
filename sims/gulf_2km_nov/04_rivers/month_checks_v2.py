"""November 2022 month checks, v2: 04d_month_v2 (Nov 1 to Nov 12 00:00) + 04e_nov12-30 (Nov 12 00:00 to Nov 30 23:00).
Copy of month_checks.py (04b + 04c) with the v2 runs and grid (sources_2022-11b), plus the surface minimum of T - Tf.

Per day, from the hourly surface output (croco_surf.nc; dry cells are -999 and left out):
  surface salinity minimum, cells with S < 0, surface T min / max / wet-cell mean,
  cells below 0 C, below the freezing point (T < -0.054 S) and at or below -1.8 C (SEA_ICE_NOFLUX threshold).
From the daily averages (croco_avg.nc): salinity minimum over all levels and T minimum over all levels.

Usage: python month_checks_v2.py  (from this folder) -> month_checks_v2.txt
"""

from pathlib import Path

import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
SPLIT = 44875.0 * 86400  # 2022-11-12 00:00 in seconds since 1900-01-01: 04d before, 04e from
PARTS = [(HERE / "04d_month_v2", None, SPLIT), (HERE / "04e_nov12-30", SPLIT, None)]

with netCDF4.Dataset(HERE / "sources_2022-11b/croco_grd_rivers.nc") as g:
    g.set_auto_mask(False)
    mask = g["mask_rho"][:] > 0
    lat, lon, h = g["lat_rho"][:], g["lon_rho"][:], g["h"][:]


def keep(t, lo, hi):
    k = np.ones(t.shape, bool)
    if lo is not None:
        k &= t >= lo
    if hi is not None:
        k &= t < hi
    return np.where(k)[0]


import csv
COAST = [(int(r["coast_j"]), int(r["coast_i"]), r["name"], float(r["flow_m3s"]))
         for r in csv.DictReader(open(HERE / "sources_2022-11b/sources.csv"))]
cj = np.array([c[0] for c in COAST]); ci = np.array([c[1] for c in COAST])
dry_hours = np.zeros(len(COAST), int)

days = {}  # day -> dict of accumulated stats
neg_cells = set()
cold_cells = {}  # (j, i) -> hours at or below -1.8
for run, lo, hi in PARTS:
    with netCDF4.Dataset(run / "croco_surf.nc") as d:
        d.set_auto_mask(False)
        t = d["scrum_time"][:]
        for k in keep(t, lo, hi):
            day = int(t[k] // 86400) - 44863  # 1 = Nov 1 (2022-11-01 = day 44864 since 1900-01-01)
            S, T = d["salt"][k], d["temp"][k]
            ok = mask & (np.abs(S) < 900) & (np.abs(T) < 900)
            dry_hours += ~ok[cj, ci]
            s, tt = S[ok], T[ok]
            r = days.setdefault(day, dict(smin=99.0, nneg=0, tmin=99.0, tmax=-99.0, tsum=0.0, n=0, hrs=0,
                                          below0=0, belowf=0, le18=0, exmin=99.0))
            r["smin"] = min(r["smin"], float(s.min()))
            r["tmin"], r["tmax"] = min(r["tmin"], float(tt.min())), max(r["tmax"], float(tt.max()))
            r["tsum"] += float(tt.sum())
            r["n"] += tt.size
            r["hrs"] += 1
            r["below0"] = max(r["below0"], int((tt < 0).sum()))
            r["belowf"] = max(r["belowf"], int((tt < -0.054 * s).sum()))
            r["exmin"] = min(r["exmin"], float((tt + 0.054 * s).min()))
            r["le18"] = max(r["le18"], int((tt <= -1.8).sum()))
            bad = ok & (S < 0)
            r["nneg"] = max(r["nneg"], int(bad.sum()))
            for j, i in np.argwhere(bad):
                neg_cells.add((j, i))
            for j, i in np.argwhere(ok & (T <= -1.8)):
                cold_cells[(j, i)] = cold_cells.get((j, i), 0) + 1
    with netCDF4.Dataset(run / "croco_avg.nc") as d:
        d.set_auto_mask(False)
        t = d["scrum_time"][:]
        for k in keep(t, lo, hi):
            day = int(t[k] // 86400) - 44863
            S, T = d["salt"][k], d["temp"][k]
            ok = np.broadcast_to(mask, S.shape) & (np.abs(S) < 900) & (np.abs(T) < 900)
            r = days.setdefault(day, {})
            r["smin3d"], r["tmin3d"] = float(S[ok].min()), float(T[ok].min())

L = ["November 2022 month checks v2: 04d (to Nov 12 00:00) + 04e (Nov 12 00:00 on); day 1 = Nov 1",
     "Surface (hourly): S min, max cells S<0 in an hour, T min/max/mean, max cells in an hour T<0, T<Tf(S), T<=-1.8, min(T-Tf)",
     "Daily average (all levels): S min, T min (daily-average record stamped at its middle)",
     "",
     f"{'day':>4} {'hrs':>4} {'Smin':>6} {'S<0':>4} {'Tmin':>6} {'Tmax':>6} {'Tmean':>6} {'T<0':>6} {'T<Tf':>5} "
     f"{'<=-1.8':>6} {'T-Tf':>6} {'Smin3d':>7} {'Tmin3d':>7}"]
for day in sorted(days):
    r = days[day]
    if "hrs" not in r:
        L.append(f"{day:>4}  (daily average only) Smin3d {r['smin3d']:.2f} Tmin3d {r['tmin3d']:.2f}")
        continue
    L.append(f"{day:>4} {r['hrs']:>4} {r['smin']:>6.2f} {r['nneg']:>4} {r['tmin']:>6.2f} {r['tmax']:>6.2f} "
             f"{r['tsum'] / r['n']:>6.2f} {r['below0']:>6} {r['belowf']:>5} {r['le18']:>6} {r['exmin']:>6.2f} "
             f"{r.get('smin3d', np.nan):>7.2f} {r.get('tmin3d', np.nan):>7.2f}")
hrs = sum(r.get("hrs", 0) for r in days.values())
L += ["", f"hours: {hrs}; cells ever S < 0: {len(neg_cells)}; cells ever T <= -1.8: {len(cold_cells)}"]
for (j, i), n in sorted(cold_cells.items(), key=lambda x: -x[1])[:10]:
    L.append(f"  T <= -1.8: {lat[j, i]:.3f}N {-lon[j, i]:.3f}W h {h[j, i]:.1f} m, {n} h")
for j, i in sorted(neg_cells)[:10]:
    L.append(f"  S < 0: {lat[j, i]:.3f}N {-lon[j, i]:.3f}W h {h[j, i]:.1f} m")
dry = [(n, COAST[k]) for k, n in enumerate(dry_hours) if n > 0]
L.append(f"source coastal cells dry some hour: {len(dry)} of {len(COAST)} "
         f"({sum(c[3] for _, c in dry):.1f} m3/s), dry >= half the hours: {sum(n >= hrs / 2 for n, _ in dry)}")
for n, c in sorted(dry, key=lambda x: -x[0])[:15]:
    L.append(f"  dry {n} h: {c[2]} ({c[0]}, {c[1]}) {c[3]:.1f} m3/s")
text = "\n".join(L)
(HERE / "month_checks_v2.txt").write_text(text + "\n")
print(text)
