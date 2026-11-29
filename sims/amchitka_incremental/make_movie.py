#!/usr/bin/env python
"""Movie of the "temp" tracer in the x-z slice from a CROCO history file.

Usage: python make_movie.py [history.nc] [movie.mp4] [--sigma]
                            [--zlim BOTTOM TOP] [--fps 12]

By default the tracer is temperature. Use --sigma when it carries sigma-theta
(lin_EOS_cff = 0 0 0 -1 0 in croco.in).
Also writes <movie>_frames.png, a six-panel still of the same run.
The colour scale is fixed for the whole movie: it spans the initial range inside
the depth window and is centred on its midpoint. Red is light, blue is dense, in both cases.
Grid values are drawn without interpolation.
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
from matplotlib.animation import FFMpegWriter, FuncAnimation
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

SURFACE, INK, INK2 = "#fcfcfb", "#0b0b0b", "#52514e"
COLORS = ["#0d366b", "#2a78d6", "#f0efec", "#e34948", "#7a1a1a"]  # cold to warm

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "font.size": 10,
})

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("history", nargs="?", default="khinst_his.nc")
parser.add_argument("movie", nargs="?", default=None)
parser.add_argument("--zlim", nargs=2, type=float, metavar=("BOTTOM", "TOP"),
                    help="depth window in m, e.g. --zlim -700 -400 (default: full depth)")
parser.add_argument("--sigma", action="store_true",
                    help="the temp tracer carries sigma-theta")
parser.add_argument("--fps", type=int, default=12)
args = parser.parse_args()
if args.sigma:
    NAME, CBAR, COLORS = "sigma-theta", "sigma-theta (kg/m³)", COLORS[::-1]
else:
    NAME, CBAR = "temperature", "temperature (°C)"
if args.movie is None:
    args.movie = "khinst_sigma.mp4" if args.sigma else "khinst_temp.mp4"
CMAP = LinearSegmentedColormap.from_list("light_dense", COLORS)

nc = netCDF4.Dataset(args.history)
time = np.asarray(nc["scrum_time"][:])
# Interior row (the outer eta rows and xi columns are boundary cells).
temp = np.ma.filled(nc["temp"][:, :, 1, 1:-1], np.nan)
zeta = np.asarray(nc["zeta"][:, 1, 1:-1])
h = np.asarray(nc["h"][1, 1:-1])
hc = float(np.ravel(nc["hc"][...])[0])
s_w, cs_w = np.asarray(nc["s_w"][:]), np.asarray(nc["Cs_w"][:])
if int(np.ravel(nc["Vtransform"][...])[0]) != 2:
    raise SystemExit("expected Vtransform = 2 (NEW_S_COORD)")

# Cell edges: x edges from the uniform spacing, z edges from the w levels.
dx = 1.0 / float(nc["pm"][1, 1])
x = np.arange(temp.shape[-1] + 1) * dx
z0 = (hc * s_w[:, None] + h[None, :] * cs_w[:, None]) / (hc + h[None, :])


def z_edges(it):
    z = zeta[it] + (zeta[it] + h) * z0
    mid = 0.5 * (z[:, 1:] + z[:, :-1])
    return np.concatenate([z[:, :1], mid, z[:, -1:]], axis=1)


x_edges = np.broadcast_to(x, (s_w.size, x.size))
zlim = tuple(args.zlim) if args.zlim else (-h.max(), 0.0)
z0_mid = 0.5 * (z_edges(0)[1:, 0] + z_edges(0)[:-1, 0])
window = temp[0][(z0_mid > zlim[0]) & (z0_mid < zlim[1])]
norm = TwoSlopeNorm(vmin=window.min(),
                    vcenter=0.5 * (window.min() + window.max()),
                    vmax=window.max())


def draw(ax, it):
    return ax.pcolormesh(x_edges, z_edges(it), temp[it], cmap=CMAP, norm=norm,
                         shading="flat", rasterized=True)


def style(ax):
    ax.set(aspect="equal", xlim=(x[0], x[-1]), ylim=zlim,
           xticks=np.linspace(x[0], x[-1], 3))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def label(ax):
    ax.set_xlabel("x (m)")
    ax.set_ylabel("z (m)")


# Movie
fig, ax = plt.subplots(figsize=(7.2, 6.4), layout="constrained")
fig.colorbar(draw(ax, 0), ax=ax, label=CBAR, shrink=0.8, extend="both")
style(ax)
label(ax)
title = ax.set_title("", loc="left")


def update(it):
    for mesh in list(ax.collections):
        mesh.remove()
    draw(ax, it)
    title.set_text(f"KH_INST {NAME}, t = {time[it]:.0f} s")
    return ax.collections


FuncAnimation(fig, update, frames=len(time), blit=False).save(
    args.movie, dpi=150,
    writer=FFMpegWriter(fps=args.fps, codec="libx264",
                        extra_args=["-pix_fmt", "yuv420p", "-crf", "18",
                                    "-movflags", "+faststart"]))
plt.close(fig)

# Still
picks = np.unique(np.linspace(0, len(time) - 1, 6).round().astype(int))
fig, axes = plt.subplots(2, 3, figsize=(11, 7), sharex=True, sharey=True,
                         layout="constrained")
for ax, it in zip(axes.flat, picks):
    mesh = draw(ax, it)
    style(ax)
    ax.set_title(f"t = {time[it]:.0f} s", loc="left")
fig.colorbar(mesh, ax=axes, label=CBAR, shrink=0.7, extend="both")
fig.supxlabel("x (m)", color=INK2)
fig.supylabel("z (m)", color=INK2)
still = args.movie.rsplit(".", 1)[0] + "_frames.png"
fig.savefig(still, dpi=130)
print(f"{args.movie}: {len(time)} frames, {len(time) / args.fps:.1f} s")
print(still)
