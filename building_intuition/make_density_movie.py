#!/usr/bin/env python
"""Movie of density in the x-z slice of one building_intuition sim, at true scale (no vertical stretch).

Usage: python make_density_movie.py SIM_FOLDER [--xlim 1200 2800] [--clim 0.15] [--dlev 0.5 | --zlev 10]
                                     [--frames 0 300 600 900 1200 1800] [--name density] [--fps 12]
                                     [--full] [--ylim -280 2]

The tracer "temp" carries density (lin_EOS_cff = 0 0 0 -1 0). Colour is density minus the starting profile,
both at the same height, so red is lighter than at the start (water pushed up from below) and blue is
heavier (pushed down). Grey lines are lines of equal density, drawn from the full density, so they
move up and down with the wave (spacing --dlev in density, or --zlev: the starting density every ZLEV metres,
for profiles whose gradient changes a lot with height). --frames picks the times shown in the still figure.
--full colours the density itself instead of the change: one colour step per --zlev metres (default 10) of the
starting profile, so the colour scale is even in height even where N changes; the colour bar is labelled in density.
Where colours fold back on themselves, heavier water sits over lighter. --ylim zooms in height. Writes NAME.mp4 and NAME_frames.png in the sim folder (NAME = density by default).
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
from matplotlib.animation import FFMpegWriter, FuncAnimation
from matplotlib.colors import LinearSegmentedColormap

SURFACE, INK, INK2 = "#fcfcfb", "#0b0b0b", "#52514e"
CMAP = LinearSegmentedColormap.from_list("light_heavy", ["#7a1a1a", "#e34948", "#f0efec", "#2a78d6", "#0d366b"])
plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "text.color": INK,
                     "axes.labelcolor": INK2, "axes.edgecolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "font.size": 10})

p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument("sim")
p.add_argument("--xlim", nargs=2, type=float, default=(1200.0, 2800.0))
p.add_argument("--clim", type=float, default=0.15, help="colour limit in kg/m3")
p.add_argument("--dlev", type=float, default=0.5, help="spacing of the equal-density lines in kg/m3")
p.add_argument("--zlev", type=float, default=None, help="space the lines by this many metres of starting height")
p.add_argument("--frames", nargs="+", type=float, default=(0, 300, 600, 900, 1200, 1800))
p.add_argument("--full", action="store_true", help="colour the density itself, not the change")
p.add_argument("--ylim", nargs=2, type=float, default=None)
p.add_argument("--name", default="density", help="output name, without .mp4")
p.add_argument("--fps", type=int, default=12)
a = p.parse_args()

nc = netCDF4.Dataset(f"{a.sim}/khinst_his.nc")
t = np.asarray(nc["scrum_time"][:])
h = np.asarray(nc["h"][1, 1:-1])
zeta = np.asarray(nc["zeta"][:, 1, 1:-1])
rho = np.asarray(nc["temp"][:, :, 1, 1:-1])
dx = 1.0 / float(nc["pm"][1, 1])
x = (np.arange(h.size) + 0.5) * dx
nr = rho.shape[1]
s_r = (np.arange(nr) + 0.5) / nr - 1.0           # Vtransform 2, hc huge: z = zeta + (zeta + h) * s
s_w = np.arange(nr + 1) / nr - 1.0
cols = (x > a.xlim[0] - dx) & (x < a.xlim[1] + dx)
x, h, zeta, rho = x[cols], h[cols], zeta[:, cols], rho[:, :, cols]

# Starting profile as a function of height, from the first record of a flat column.
flat = int(np.argmax(h))
z0 = zeta[0, flat] + (zeta[0, flat] + h[flat]) * s_r
r0 = rho[0, :, flat]


def zr(it):
    return zeta[it] + (zeta[it] + h) * s_r[:, None]


def zw(it):
    return zeta[it] + (zeta[it] + h) * s_w[:, None]


def anomaly(it):
    return rho[it] - np.interp(zr(it), z0, r0)


xe = np.concatenate([x - dx / 2, [x[-1] + dx / 2]])
if a.zlev:
    levels = np.unique(np.interp(np.arange(-a.zlev / 2, z0[0], -a.zlev), z0, r0))
else:
    levels = np.arange(np.ceil(r0.min() / a.dlev) * a.dlev, r0.max(), a.dlev)


if a.full:
    from matplotlib.colors import BoundaryNorm
    step = a.zlev or 10.0
    lo_, hi_ = a.ylim if a.ylim else (z0[0], z0[-1])
    zb = np.arange(np.floor(lo_ / step) * step, hi_ + step, step)          # band edges in starting height
    FULL_CMAP = plt.get_cmap("viridis_r", zb.size - 1)
    FULL_NORM = BoundaryNorm(zb, zb.size - 1, extend="neither")


def start_height(it):
    return np.interp(rho[it], r0[::-1], z0[::-1])          # height this density had at the start


def draw(ax, it):
    ze = zw(it)
    ze = np.concatenate([ze[:, :1], 0.5 * (ze[:, 1:] + ze[:, :-1]), ze[:, -1:]], axis=1)
    if a.full:
        mesh = ax.pcolormesh(np.broadcast_to(xe, ze.shape), ze, start_height(it), cmap=FULL_CMAP, norm=FULL_NORM,
                             shading="flat", rasterized=True)
    else:
        mesh = ax.pcolormesh(np.broadcast_to(xe, ze.shape), ze, anomaly(it), cmap=CMAP, vmin=-a.clim, vmax=a.clim,
                             shading="flat", rasterized=True)
    ax.contour(np.broadcast_to(x, (nr, x.size)), zr(it), rho[it], levels=levels, colors=INK2, linewidths=0.6)
    ax.fill_between(x, -h, -h.max() - 5, color="#8a8780", lw=0)
    ax.set(aspect="equal", xlim=a.xlim, ylim=a.ylim if a.ylim else (-h.max() - 2, 2))
    ax.spines[["top", "right"]].set_visible(False)
    return mesh


fig, ax = plt.subplots(figsize=(11, 3.4), layout="constrained")
def colorbar(mesh, axes, shrink):
    if not a.full:
        return fig.colorbar(mesh, ax=axes, label="density change (kg/m³)", shrink=shrink, extend="both")
    lo, hi = a.ylim if a.ylim else (z0[0], z0[-1])
    ticks = zb[(zb >= lo - 1e-6) & (zb <= hi + 1e-6)][::2]
    cb = fig.colorbar(mesh, ax=axes, shrink=shrink, ticks=ticks)
    cb.ax.set_yticklabels([f"{v:.2f}" for v in np.interp(ticks, z0, r0)])
    cb.ax.set_ylim(lo, hi)
    cb.set_label(f"density (kg/m³ - 1000), one colour per {step:g} m of the start")
    return cb


colorbar(draw(ax, 0), ax, 0.9)
ax.set(xlabel="x (m)", ylabel="z (m)")


def update(it):
    for c in list(ax.collections):
        c.remove()
    draw(ax, it)
    what = "density" if a.full else "density change and lines of equal density"
    ax.set_title(f"{a.sim}: {what}, t = {t[it]:.0f} s, true scale", loc="left")
    return ax.collections


FuncAnimation(fig, update, frames=len(t), blit=False).save(
    f"{a.sim}/{a.name}.mp4", dpi=150,
    writer=FFMpegWriter(fps=a.fps, codec="libx264",
                        extra_args=["-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart"]))
plt.close(fig)

picks = [int(np.argmin(np.abs(t - s))) for s in a.frames]
fig, axes = plt.subplots(len(picks), 1, figsize=(11, 2.15 * len(picks) + 0.1), sharex=True, layout="constrained")
for ax, it in zip(axes, picks):
    mesh = draw(ax, it)
    ax.set_title(f"t = {t[it]:.0f} s", loc="left")
colorbar(mesh, axes, 0.5)
fig.supxlabel("x (m)", color=INK2)
fig.supylabel("z (m)", color=INK2)
fig.savefig(f"{a.sim}/{a.name}_frames.png", dpi=110)
an = np.array([np.abs(anomaly(i)).max() for i in picks])
print(f"{a.sim}/{a.name}.mp4: {len(t)} frames, {len(t) / a.fps:.1f} s; largest |change| at "
      + ", ".join(f"{t[i]:.0f} s {v:.3f}" for i, v in zip(picks, an)))
