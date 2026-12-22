"""Checks of a 03a (no-river) test run and its bulk forcing file.

Usage: python check_03a.py SIM_03_ATMOSPHERE_DIR BULK_FILE
Prints: bulk records, spacing, NaN and ranges (with the west column mean); the run's MAIN lines;
daily-mean SST mean/min/max, NaN on wet cells, max |u|; count of dry-cell fills (-999) in zeta.
"""

import sys
from pathlib import Path

import netCDF4 as nc
import numpy as np

d = Path(sys.argv[1])
b = nc.Dataset(d / sys.argv[2])
t = b["bulk_time"][:]
print(f"bulk: {len(t)} records {t[0]:.4f} -> {t[-1]:.4f}, spacing {np.unique(np.round(np.diff(t) * 24, 4))} h")
for v in b.variables:
    if b[v].ndim == 3:
        a = np.ma.filled(b[v][:].astype(float), np.nan)
        print(f"  {v:9s} nan={int(np.isnan(a).sum())} min={np.nanmin(a):.4g} max={np.nanmax(a):.4g} "
              f"mean={np.nanmean(a):.4g} westcol={np.nanmean(a[:, :, 1]):.4g}")
log = (d / "03a_atmosphere" / "croco.log").read_text().splitlines()
print([l.strip() for l in log if "MAIN" in l or "BLOW" in l][-3:])
g = nc.Dataset(d / "croco_grd.nc")
m = g["mask_rho"][:] == 1
a = nc.Dataset(d / "03a_atmosphere" / "croco_avg.nc")
a.set_auto_mask(False)
for k in range(a["temp"].shape[0]):
    T = a["temp"][k, -1][m]
    T = T[T > -100]
    print(f"  day {k}: SST mean {T.mean():.2f} min {T.min():.2f} max {T.max():.2f}, NaN on wet {int(np.isnan(a['temp'][k][:, m]).sum())}")
u = a["u"][-1]
print("  max |u| last daily mean", float(np.abs(u[np.abs(u) < 100]).max()))
h = nc.Dataset(d / "03a_atmosphere" / "croco_his.nc")
h.set_auto_mask(False)
z = h["zeta"][:]
print("  history records", z.shape[0], "| wet cells ever -999 (dry flats)", int(((z < -100) & m[None]).any(0).sum()),
      "| zeta range on wet", float(z[(z > -100) & m[None]].min()), float(z[(z > -100) & m[None]].max()))
