"""Make land of wet cells above MSL (h < 0) within N cells of an open edge, then rebuild mask_u/v/psi where stored.

Usage: python fix_edge_flats.py GRID [N=4]. Keeps the input as <name>_v1.nc (once) and rewrites GRID.
Why: open-boundary forcing keeps such flats flooded; one blew up unalaska_2km_dec 03a (2026-12-18).
"""
import shutil, sys
from pathlib import Path
import numpy as np, netCDF4
from scipy import ndimage

grd = Path(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
v1 = grd.with_name(grd.stem + "_v1.nc")
if not v1.exists():
    shutil.copy2(grd, v1)
with netCDF4.Dataset(grd, "a") as g:
    h = g["h"][:]; m = np.array(g["mask_rho"][:])
    edge = np.zeros(m.shape, bool); edge[:n] = edge[-n:] = True; edge[:, :n] = edge[:, -n:] = True
    hit = edge & (m > 0.5) & (h < 0)
    m[hit] = 0
    lab, nlab = ndimage.label(m > 0.5)
    sizes = ndimage.sum(np.ones_like(m), lab, range(1, nlab + 1))
    keep = 1 + int(np.argmax(sizes)); cut = (m > 0.5) & (lab != keep)
    m[cut] = 0
    g["mask_rho"][:] = m
    for k, a in [("mask_u", m[:, :-1] * m[:, 1:]), ("mask_v", m[:-1] * m[1:]),
                 ("mask_psi", m[:-1, :-1] * m[:-1, 1:] * m[1:, :-1] * m[1:, 1:])]:
        if k in g.variables:  # CROCO derives these from mask_rho; only some grids store them
            g[k][:] = a
    lat, lon = g["lat_rho"][:], g["lon_rho"][:]
    print(f"{grd}: {int(hit.sum())} edge-flat cells made land, {int(cut.sum())} cut-off wet cells made land; wet now {int(m.sum())}")
    for j, i in zip(*np.nonzero(hit | cut)):
        print(f"  j {j} i {i}  {lat[j, i]:.3f}N {-lon[j, i]:.3f}W  h {h[j, i]:.1f}")
