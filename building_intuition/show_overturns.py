#!/usr/bin/env python
"""Picture of the Thorpe overturns in one record of a sim: where they are, how many separate ones, and what a column
looks like before and after sorting.

Usage (from building_intuition/): python show_overturns.py SIM_FOLDER [--t 6000] [--xlim 1500 2650] [--zlim 60 140]

thorpe.py finds overturns column by column (as from field profiles), so one fold that spans many columns is counted
once per column. Here the overturned cells of all columns are also joined into connected regions in x-z (cells that
touch side by side or above/below), which counts each fold once. Writes SIM/overturns_tNNNN.png.
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
from scipy import ndimage

G, RHO0, DEPTH = 9.81, 1000.0, 280.0
p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument("sim")
p.add_argument("--t", type=float, default=6000.0)
p.add_argument("--xlim", nargs=2, type=float, default=(1500.0, 2650.0))
p.add_argument("--zlim", nargs=2, type=float, default=(60.0, 140.0))
a = p.parse_args()


def overturns(rho, z):
    order = np.argsort(-rho, kind="stable")
    rs = rho[order]
    disp = np.empty(rho.size)
    disp[order] = z - z[order]
    d = np.argsort(order) - np.arange(rho.size)
    c = np.cumsum(d)
    out, i = [], 0
    while i < rho.size:
        if d[i] == 0:
            i += 1
            continue
        j = i
        while c[j] != 0:
            j += 1
        if rho[i:j + 1].max() - rho[i:j + 1].min() > 1e-4:
            out.append((i, j, float(np.sqrt(np.mean(disp[i:j + 1]**2)))))
        i = j + 1
    return out, rs, disp


nc = netCDF4.Dataset(f"{a.sim}/khinst_his.nc")
t = np.asarray(nc["scrum_time"][:])
it = int(np.argmin(np.abs(t - a.t)))
h = np.asarray(nc["h"][1, :])
x = (np.arange(h.size) - 0.5) * 10.0
nr = nc["temp"].shape[1]
s_r = (np.arange(nr) + 0.5) / nr - 1.0
s_w = np.arange(nr + 1) / nr - 1.0
zeta = np.asarray(nc["zeta"][it, 1, :])
R = np.asarray(nc["temp"][it, :, 1, :])
zr = zeta + (zeta + h) * s_r[:, None] + DEPTH          # heights above the mean floor
zw = zeta + (zeta + h) * s_w[:, None] + DEPTH
cols = np.where((x > 1300) & (x < 2800))[0]

mask = np.zeros(R.shape, bool)
ltmap = np.full(R.shape, np.nan)
col_patches = []
for c_ in cols:
    ps, _, _ = overturns(R[:, c_], zr[:, c_])
    for i0, i1, lt in ps:
        mask[i0:i1 + 1, c_] = True
        ltmap[i0:i1 + 1, c_] = lt
        col_patches.append((c_, i0, i1, lt))
lab, nreg = ndimage.label(mask)
sizes = ndimage.sum(mask, lab, range(1, nreg + 1))
widths = [np.ptp(np.where(lab == k)[1]) * 10 + 10 for k in range(1, nreg + 1)]
heights = [np.ptp(zr[lab == k]) + 2 for k in range(1, nreg + 1)]
print(f"{a.sim} t = {t[it]:.0f} s: {len(col_patches)} column overturns (one per column crossing a fold), "
      f"{nreg} connected regions in x-z")
for k in np.argsort(sizes)[::-1][:12]:
    zz = zr[lab == k + 1]
    xx = np.broadcast_to(x, R.shape)[lab == k + 1]
    print(f"  region {k + 1}: {int(sizes[k])} cells, x {xx.min():.0f}-{xx.max():.0f} m (width {widths[k]:.0f} m), "
          f"height {zz.min():.0f}-{zz.max():.0f} m (thickness up to {heights[k]:.0f} m)")

# Pick three example columns: the deepest overturn, a typical one, a small one
cp = sorted(col_patches, key=lambda q: q[3])
ex = [cp[-1], cp[len(cp) // 2], cp[0]] if cp else []

ink, ink2 = "#0b0b0b", "#52514e"
plt.rcParams.update({"figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "axes.edgecolor": ink2,
                     "axes.labelcolor": ink2, "xtick.color": ink2, "ytick.color": ink2, "font.size": 9})
fig = plt.figure(figsize=(13, 8.5), layout="constrained")
gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1])
ax = fig.add_subplot(gs[0, :])
# Full density, with tight levels so folds show, then overturned cells
ze = np.concatenate([zw[:, :1], 0.5 * (zw[:, 1:] + zw[:, :-1]), zw[:, -1:]], axis=1)
xe = np.concatenate([x - 5, [x[-1] + 5]])
sel = (x > a.xlim[0] - 20) & (x < a.xlim[1] + 20)
selE = np.concatenate([sel, [sel[-1]]]) | np.concatenate([[sel[0]], sel])
band = (zr[:, sel].mean(1) > a.zlim[0] - 5) & (zr[:, sel].mean(1) < a.zlim[1] + 5)
rmin, rmax = R[band][:, sel].min(), R[band][:, sel].max()
mesh = ax.pcolormesh(np.broadcast_to(xe[selE], ze[:, selE].shape), ze[:, selE], R[:, sel], cmap="Greys",
                     vmin=rmin, vmax=rmax, shading="flat", rasterized=True)
ax.contour(np.broadcast_to(x[sel], (nr, sel.sum())), zr[:, sel], R[:, sel],
           levels=np.linspace(rmin, rmax, 30), colors="#2a78d6", linewidths=0.5)
ov = np.where(mask, 1.0, np.nan)
ax.pcolormesh(np.broadcast_to(xe[selE], ze[:, selE].shape), ze[:, selE], ov[:, sel], cmap="autumn",
              vmin=0, vmax=1, shading="flat", alpha=0.55, rasterized=True)
for k, (c_, i0, i1, lt) in enumerate(ex):
    ax.axvline(x[c_], color=["#d6264f", "#e8902a", "#7a4fb0"][k], lw=1.2, ls="--")
ax.set(xlim=a.xlim, ylim=a.zlim, xlabel="x (m)", ylabel="height above mean floor (m)")
ax.set_title(f"{a.sim}, t = {t[it]:.0f} s: density (grey, darker = heavier), equal-density lines (blue), "
             f"overturned cells (yellow).  {len(col_patches)} column overturns, {nreg} separate regions",
             loc="left", fontsize=9)
fig.colorbar(mesh, ax=ax, label="density (kg/m³ - 1000)", shrink=0.8)
for k, (c_, i0, i1, lt) in enumerate(ex):
    a2 = fig.add_subplot(gs[1, k])
    lo, hi = max(i0 - 6, 0), min(i1 + 7, nr)
    _, rs, disp = overturns(R[:, c_], zr[:, c_])
    a2.plot(R[lo:hi, c_], zr[lo:hi, c_], "o-", color=ink, ms=3, lw=1, label="model")
    a2.plot(rs[lo:hi], zr[lo:hi, c_], "s--", color="#2a78d6", ms=3, lw=1, label="sorted (stable)")
    a2.axhspan(zr[i0, c_], zr[i1, c_], color="#f5a623", alpha=0.25, lw=0)
    a2.set(xlabel="density (kg/m³ - 1000)", ylabel="height (m)" if k == 0 else None,
           title=f"column x = {x[c_]:.0f} m: overturn {zr[i1, c_] - zr[i0, c_] + 2:.0f} m thick, L_T = {lt:.1f} m",
           )
    a2.title.set_fontsize(8.5)
    a2.title.set_color(["#d6264f", "#e8902a", "#7a4fb0"][k])
    a2.ticklabel_format(useOffset=False)
    if k == 0:
        a2.legend(frameon=False, fontsize=8)
    for s_ in ("top", "right"):
        a2.spines[s_].set_visible(False)
out = f"{a.sim}/overturns_t{int(t[it])}.png"
fig.savefig(out, dpi=130)
print(out)
