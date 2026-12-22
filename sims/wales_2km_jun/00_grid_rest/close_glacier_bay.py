"""Close the two places where the north edge (59.0N) cuts Glacier Bay: make the edge row land there.

The bay was tide-forced from the open north edge and from Icy Strait at once; the flow through
Sitakaday Narrows grew every tide (8.5 m/s) and 03a blew up on day 2 (2026-12-19). Keeps croco_grd_v1.nc.
"""
import shutil
from pathlib import Path
import numpy as np, netCDF4
from scipy import ndimage

grd = Path("croco_grd.nc"); v1 = Path("croco_grd_v1.nc")
if not v1.exists():
    shutil.copy2(grd, v1)
with netCDF4.Dataset(v1) as g:
    m = np.array(g["mask_rho"][:]); lon = g["lon_rho"][-1]
CUTS = [(-137.05, -136.88), (-136.20, -136.06)]  # West Arm, main arm (lon of the wet stretches on the edge row)
for lo0, lo1 in CUTS:
    i = np.nonzero((lon >= lo0) & (lon <= lo1) & (m[-1] > 0.5))[0]
    print(f"edge row: {len(i)} cells made land at {lon[i[0]]:.3f} to {lon[i[-1]]:.3f}")
    m[-1, i] = 0
lab, n = ndimage.label(m > 0.5)
print("connected wet bodies:", n)
with netCDF4.Dataset(grd, "a") as g:
    g["mask_rho"][:] = m
    for k, a in [("mask_u", m[:, :-1] * m[:, 1:]), ("mask_v", m[:-1] * m[1:]),
                 ("mask_psi", m[:-1, :-1] * m[:-1, 1:] * m[1:, :-1] * m[1:, 1:])]:
        if k in g.variables:
            g[k][:] = a
    print("wet now", int(m.sum()))
