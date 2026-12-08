"""Surface salinity minimum per hour in croco_surf.nc, dry cells (-999) and land left out; cells below 0 listed."""
import netCDF4, numpy as np
d = netCDF4.Dataset("croco_surf.nc"); d.set_auto_mask(False)
g = netCDF4.Dataset("../sources_2022-04/croco_grd_rivers.nc"); g.set_auto_mask(False)
mask = g["mask_rho"][:] > 0; lat, lon, h = g["lat_rho"][:], g["lon_rho"][:], g["h"][:]
name = [v for v in ("sustr", "salt", "SSS", "salt_surf") if v in d.variables]
s = d["salt"] if "salt" in d.variables else None
print("vars:", [v for v in d.variables if "salt" in v.lower()])
S = d["salt"][:]
S = S[:, -1] if S.ndim == 4 else S
neg_hours, cells, mins = 0, set(), []
for t in range(S.shape[0]):
    a = S[t]; ok = mask & (np.abs(a) < 900)
    mins.append(a[ok].min())
    bad = ok & (a < 0)
    if bad.any():
        neg_hours += 1
        for j, i in np.argwhere(bad): cells.add((j, i))
print(f"hours: {S.shape[0]}, overall min {min(mins):.3f} (hour {int(np.argmin(mins))}), hours with S<0: {neg_hours}, cells: {len(cells)}")
for j, i in sorted(cells):
    col = S[:, j, i]; col = col[np.abs(col) < 900]
    print(f"  {lat[j,i]:.3f}N {lon[j,i]:.3f}W h {h[j,i]:.1f}: min {col.min():.2f}, hours<0 {(col<0).sum()}")
a = netCDF4.Dataset("croco_avg.nc"); a.set_auto_mask(False); Sa = a["salt"][:]
for t in range(Sa.shape[0]):
    x = Sa[t]; ok = np.broadcast_to(mask, x.shape) & (np.abs(x) < 900)
    print(f"daily mean {t}: min over all levels {x[ok].min():.3f}")
