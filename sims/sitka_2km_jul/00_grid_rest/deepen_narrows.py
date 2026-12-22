"""Set a 15 m minimum depth on the wet cells of the Sitakaday Narrows sill (Glacier Bay entrance).

Usage: python deepen_narrows.py GRID ...   Keeps each input as <name>_pre_narrows.nc (once).
Why (2026-12-19): in the July month the spring-tide flow over the sill's shallow east flank (h 3-10 m)
reached 6.5 m/s (Froude ~0.9) and the run blew up there on Jul 15 (perigean spring tide after the
Jul 13 supermoon). Real currents there peak near 3.5-4 m/s; the real sill is ~25 m or deeper.
"""
import shutil, sys
from pathlib import Path
import numpy as np, netCDF4

HMIN = 15.0
LAT, LON = (58.43, 58.53), (-136.17, -135.89)  # the sill: rows j 469-473, columns i 83-90 of the 304 x 500 grid
for p in map(Path, sys.argv[1:]):
    keep = p.with_name(p.stem + "_pre_narrows.nc")
    if not keep.exists():
        shutil.copy2(p, keep)
    with netCDF4.Dataset(p, "a") as g:
        h = np.array(g["h"][:]); m = g["mask_rho"][:]; la = g["lat_rho"][:]; lo = g["lon_rho"][:]
        box = (la >= LAT[0]) & (la <= LAT[1]) & (lo >= LON[0]) & (lo <= LON[1]) & (m > 0.5)
        hit = box & (h < HMIN)
        for j, i in zip(*np.nonzero(hit)):
            print(f"{p}: j {j} i {i} {la[j, i]:.3f}N {-lo[j, i]:.3f}W h {h[j, i]:.1f} -> {HMIN}")
        h[hit] = HMIN
        g["h"][:] = h
        print(f"{p}: {int(hit.sum())} cells deepened")
