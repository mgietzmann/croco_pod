#!/usr/bin/env python
"""Still of one Q4/Q5 sim with the theoretical path of wave energy (ray) from each bump crest, and the breaking seen.

Usage (from building_intuition/): python make_ray_figure.py SIM_FOLDER [--t 6000] [--xlim 1200 2800] [--clim 0.2]
                                                          [--zoom 1850 2150] [--zlev 10]

Background: density change from the start (as make_density_movie.py), true scale, at the record nearest --t.
Ray (linear theory, f = 0, steady lee wave, U(z) and N(z) from make_inputs.py as in analyze.py):
  ground-frame group velocity (U K^2 / kappa^2, U K m / kappa^2), kappa^2 = K^2 + m^2 = N^2 / U^2,
  so the path has dx/dz = K / m and the time to climb is the integral of dz / (U K m / kappa^2).
Dots on the ray mark every 500 s after leaving the crest. The ray is drawn in red where the theory steepness
(m times lift) is above 1. Measured breaking: black dots at cells where density is lower below than above by more
than 1e-4 kg/m3 at that record. Writes SIM/ray_tNNNN.png.
"""
import argparse
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

SURFACE, INK, INK2 = "#fcfcfb", "#0b0b0b", "#52514e"
CMAP = LinearSegmentedColormap.from_list("light_heavy", ["#7a1a1a", "#e34948", "#f0efec", "#2a78d6", "#0d366b"])
plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "text.color": INK,
                     "axes.labelcolor": INK2, "axes.edgecolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "font.size": 10})

p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument("sim")
p.add_argument("--t", type=float, default=6000.0)
p.add_argument("--xlim", nargs=2, type=float, default=(1200.0, 2800.0))
p.add_argument("--zoom", nargs=2, type=float, default=(1850.0, 2150.0))
p.add_argument("--clim", type=float, default=0.2)
p.add_argument("--zlev", type=float, default=10.0)
a = p.parse_args()

src = open(f"{a.sim}/make_inputs.py").read()


def par(name):
    m = re.search(rf"^{name} = ([0-9.eE+-]+)", src, re.M)
    return float(m.group(1)) if m else None


U0, N0, H0, ZC, NTOP, ZN = (par(n) for n in ("U", "NFREQ", "H0", "ZC", "NTOP", "ZN"))
DEPTH, WL = 280.0, 160.0
K = 2 * np.pi / WL


def u_bg(z):
    return U0 * np.clip(1.0 - z / ZC, 0.0, None) if ZC else np.full_like(z, U0)


def n_bg(z):
    return N0 + (NTOP - N0) * np.clip(z / ZN, 0.0, 1.0) if NTOP else np.full_like(z, N0)


# Ray from the mean floor upward (heights above the mean floor)
zt = np.arange(0.0, 279.0, 0.25)
ut, nt = u_bg(zt), n_bg(zt)
ok = ut > 1e-4
m2 = np.where(ok, nt**2 / np.maximum(ut, 1e-4)**2 - K**2, np.nan)
mt = np.sqrt(np.where(m2 > 0, m2, np.nan))
kap2 = K**2 + mt**2
cgx, cgz = ut * K**2 / kap2, ut * K * mt / kap2
lift = H0 * np.sqrt(mt[0] * ut[0]**2 / (mt * ut**2))
steep = mt * lift
good = np.isfinite(cgz) & (cgz > 1e-6)
zt, cgx, cgz, steep = zt[good], cgx[good], cgz[good], steep[good]
dz = np.diff(zt)
xs = np.concatenate([[0.0], np.cumsum(dz * 0.5 * (cgx[1:] / cgz[1:] + cgx[:-1] / cgz[:-1]))])
ts = np.concatenate([[0.0], np.cumsum(dz * 0.5 * (1 / cgz[1:] + 1 / cgz[:-1]))])
keep = ts <= a.t                                   # only the part reached by time t
print(f"ray: reaches {zt[keep][-1]:.1f} m by {a.t:.0f} s, drifting {xs[keep][-1]:.1f} m downstream; "
      f"theory steepness 1 at {zt[np.argmax(steep >= 1)]:.1f} m, {ts[np.argmax(steep >= 1)]:.0f} s, "
      f"x drift {xs[np.argmax(steep >= 1)]:.1f} m" if (steep >= 1).any() else "")

# Model fields
nc = netCDF4.Dataset(f"{a.sim}/khinst_his.nc")
t = np.asarray(nc["scrum_time"][:])
it = int(np.argmin(np.abs(t - a.t)))
h = np.asarray(nc["h"][1, 1:-1])
dx = 1.0 / float(nc["pm"][1, 1])
x = (np.arange(h.size) + 0.5) * dx
nr = nc["temp"].shape[1]
s_r = (np.arange(nr) + 0.5) / nr - 1.0
s_w = np.arange(nr + 1) / nr - 1.0
zeta0 = np.asarray(nc["zeta"][0, 1, 1:-1])
zeta = np.asarray(nc["zeta"][it, 1, 1:-1])
rho0 = np.asarray(nc["temp"][0, :, 1, 1:-1])
rho = np.asarray(nc["temp"][it, :, 1, 1:-1])
flat = int(np.argmax(h))
z0 = zeta0[flat] + (zeta0[flat] + h[flat]) * s_r
r0 = rho0[:, flat]
zr = zeta + (zeta + h) * s_r[:, None]
zw = zeta + (zeta + h) * s_w[:, None]
anom = rho - np.interp(zr, z0, r0)
levels = np.unique(np.interp(np.arange(-a.zlev / 2, z0[0], -a.zlev), z0, r0))
bad = np.diff(rho, axis=0) > 1e-4
xb = np.broadcast_to(x, bad.shape)[bad]
zb = zw[1:-1][bad]

# Bump crests (shallowest points of each full bump)
bump = h < DEPTH - 0.5 * H0
crests = [x[i] for i in range(1, h.size - 1) if bump[i] and h[i] <= h[i - 1] and h[i] < h[i + 1]]


def panel(ax, xlim, ylim, label_times):
    ze = np.concatenate([zw[:, :1], 0.5 * (zw[:, 1:] + zw[:, :-1]), zw[:, -1:]], axis=1)
    xe = np.concatenate([x - dx / 2, [x[-1] + dx / 2]])
    mesh = ax.pcolormesh(np.broadcast_to(xe, ze.shape), ze, anom, cmap=CMAP, vmin=-a.clim, vmax=a.clim,
                         shading="flat", rasterized=True)
    ax.contour(np.broadcast_to(x, (nr, x.size)), zr, rho, levels=levels, colors=INK2, linewidths=0.5)
    ax.fill_between(x, -h, -DEPTH - 20, color="#8a8780", lw=0)
    if ZC:
        ax.axhline(ZC - DEPTH, color=INK2, lw=0.8, ls=":")
        ax.text(xlim[0] + 0.01 * (xlim[1] - xlim[0]), ZC - DEPTH + 2, "current = 0 above", color=INK2, fontsize=8)
    for xc in crests:
        hc = h[np.argmin(np.abs(x - xc))]
        zz = zt[keep] - DEPTH
        zz = np.where(zz < -hc, -hc, zz)
        xx = xc + xs[keep]
        hot = steep[keep] >= 1
        ax.plot(xx, zz, color="#f2c14e", lw=2.2, solid_capstyle="round")
        ax.plot(np.where(hot, xx, np.nan), np.where(hot, zz, np.nan), color="#ff1f8e", lw=2.6)
        tk = np.arange(500.0, a.t + 1, 500.0)
        tk = tk[tk <= ts[keep][-1]]
        ax.plot(np.interp(tk, ts, xc + xs), np.interp(tk, ts, zt) - DEPTH, "o", ms=3.5, mfc="#f2c14e",
                mec=INK, mew=0.6)
        if label_times and xlim[0] < xc < xlim[1]:
            for tv in tk[::2]:
                ax.annotate(f"{tv:.0f} s", (np.interp(tv, ts, xc + xs), np.interp(tv, ts, zt) - DEPTH),
                            xytext=(6, -2), textcoords="offset points", fontsize=7.5, color=INK)
    ax.plot(xb, zb, ".", color=INK, ms=1.6)
    ax.set(aspect="equal", xlim=xlim, ylim=ylim)
    ax.spines[["top", "right"]].set_visible(False)
    return mesh


fig, axes = plt.subplots(2, 1, figsize=(12, 9.5), layout="constrained",
                         gridspec_kw=dict(height_ratios=[1, 2.6]))
panel(axes[0], a.xlim, (-DEPTH - 2, 2), False)
axes[0].set_title(f"{a.sim}, t = {t[it]:.0f} s, true scale: density change, rays from each crest", loc="left")
mesh = panel(axes[1], a.zoom, (-DEPTH - 2, -DEPTH + 200), True)
axes[1].set_title("zoom", loc="left")
axes[0].axvspan(*a.zoom, color=INK2, alpha=0.06, lw=0)
fig.colorbar(mesh, ax=axes, label="density change (kg/m³)", shrink=0.6, extend="both")
fig.supxlabel("x (m)", color=INK2)
fig.supylabel("z (m)", color=INK2)
from matplotlib.lines import Line2D
axes[1].legend(handles=[Line2D([], [], color="#f2c14e", lw=2.2, label="energy path, theory (dots every 500 s)"),
                        Line2D([], [], color="#ff1f8e", lw=2.6, label="theory steepness above 1"),
                        Line2D([], [], ls="", marker=".", color=INK, label="measured density inversion")],
               loc="upper right", frameon=True, fontsize=8.5, framealpha=0.9)
out = f"{a.sim}/ray_t{int(t[it])}.png"
fig.savefig(out, dpi=130)
print(f"{out}: {bad.sum()} inverted cells; crests at {[round(c) for c in crests]}")
