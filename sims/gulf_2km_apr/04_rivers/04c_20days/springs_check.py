"""04c through the April springs: per-day surface salinity minimum, cells below 0, and source coastal/head
cells that go dry (surface salt written as -999), over the whole run."""
import netCDF4, numpy as np, pandas as pd
d = netCDF4.Dataset("croco_surf.nc"); d.set_auto_mask(False)
g = netCDF4.Dataset("../sources_2022-04/croco_grd_rivers.nc"); g.set_auto_mask(False)
mask = g["mask_rho"][:] > 0; lat, lon, h = g["lat_rho"][:], g["lon_rho"][:], g["h"][:]
S = d["salt"][:]; S = S[:, -1] if S.ndim == 4 else S
nt = S.shape[0]; dry = np.abs(S) > 900
ok = mask[None] & ~dry
print(f"hours: {nt} (record 0 = Apr 1 01:00)")
for day in range(nt // 24 + (nt % 24 > 0)):
    sl = slice(day * 24, min(nt, day * 24 + 24)); a = S[sl]; o = ok[sl]
    print(f"  day {day:2d} (Apr {day+1:2d}): surface S min {a[o].min():6.2f}, cell-hours < 0: {int((o & (a < 0)).sum())}")
neg = ok & (S < 0)
for j, i in np.argwhere(neg.any(0)):
    col = S[:, j, i]; hrs = np.where(neg[:, j, i])[0]
    print(f"  S<0 at {lat[j,i]:.3f}N {lon[j,i]:.3f}W h {h[j,i]:.1f}: min {col[~dry[:, j, i]].min():.2f}, {len(hrs)} h, hours {hrs.min()}-{hrs.max()}")
df = pd.read_csv("../sources_2022-04/sources.csv")
for kind in ("coast", "head"):
    J, I = df[f"{kind}_j"].astype(int), df[f"{kind}_i"].astype(int)
    nd = dry[:, J, I].sum(0); sel = nd > 0
    print(f"{kind} cells dry some hours: {sel.sum()} of {len(df)} sources ({df.flow_m3s[sel].sum():.0f} m3/s)")
    for r, n in zip(df[sel].itertuples(), nd[sel]):
        hrs = np.where(dry[:, int(getattr(r, f'{kind}_j')), int(getattr(r, f'{kind}_i'))])[0]
        print(f"    {r.name} {r.flow_m3s:.1f} m3/s at {getattr(r, f'{kind}_lat'):.3f}N {getattr(r, f'{kind}_lon'):.3f}W: {n} h, hours {hrs.min()}-{hrs.max()}, carve {r.carve_cells}")
