"""July 2022 month checks: 04b_month (Jul 1 to Jul 15 00:00) + 04c_jul15-31 (Jul 15 00:00 to Jul 31 23:00, from the 04b restart).
Copy of sims/unalaska_2km_dec/04_rivers/month_checks.py with the Sitka runs, grid (sources_2022-07, deepened sill) and dates; two parts as in gulf_2km_nov.

Per day, from the hourly surface output (croco_surf.nc; dry cells are -999 and left out):
  surface salinity minimum, cells with S < 0, surface T min / max / wet-cell mean,
  cells below 0 C, below the freezing point (T < -0.054 S) and at or below -1.8 C (SEA_ICE_NOFLUX threshold).
From the daily averages (croco_avg.nc): salinity minimum over all levels and T minimum over all levels.

Usage: python month_checks.py  (from this folder) -> month_checks_v1.txt
"""

from pathlib import Path

import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
SPLIT = 44755.0 * 86400  # 2022-07-15 00:00 in seconds since 1900-01-01: 04b before, 04c from
PARTS = [(HERE / "04b_month_v1", None, SPLIT), (HERE / "04c_jul15-31_v1", SPLIT, None)]

with netCDF4.Dataset(HERE / "sources_2022-07/croco_grd_rivers.nc") as g:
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


days = {}  # day -> dict of accumulated stats
neg_cells = set()
cold_cells = {}  # (j, i) -> hours at or below -1.8
for run, lo, hi in PARTS:
    with netCDF4.Dataset(run / "croco_surf.nc") as d:
        d.set_auto_mask(False)
        t = d["scrum_time"][:]
        for k in keep(t, lo, hi):
            day = int(t[k] // 86400) - 44740  # 1 = Jul 1 (2022-07-01 = day 44741 since 1900-01-01)
            S, T = d["salt"][k], d["temp"][k]
            ok = mask & (np.abs(S) < 900) & (np.abs(T) < 900)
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
            day = int(t[k] // 86400) - 44740
            S, T = d["salt"][k], d["temp"][k]
            ok = np.broadcast_to(mask, S.shape) & (np.abs(S) < 900) & (np.abs(T) < 900)
            r = days.setdefault(day, {})
            r["smin3d"], r["tmin3d"] = float(S[ok].min()), float(T[ok].min())

L = ["July 2022 month checks v1: sitka_2km_jul 04b_month_v1 + 04c_jul15-31_v1",
     "Surface (hourly): S min, max cells S<0 in an hour, T min/max/mean, max cells in an hour T<0, T<Tf(S), T<=-1.8",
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
text = "\n".join(L)
(HERE / "month_checks_v1.txt").write_text(text + "\n")
print(text)
