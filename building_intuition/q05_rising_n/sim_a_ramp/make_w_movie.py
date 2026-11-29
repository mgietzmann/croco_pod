#!/usr/bin/env python
"""Movie of a run blowing up: w in x-z, free surface, and growth of the maxima.

Usage: python make_blowup_movie.py [history.nc] [movie.mp4] [--wmax 0.6] [--fps 10]
"""
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
from matplotlib.animation import FFMpegWriter, FuncAnimation
from matplotlib.colors import LinearSegmentedColormap

SURFACE, INK, INK2, BLUE, RED = "#fcfcfb", "#0b0b0b", "#52514e", "#2a78d6", "#e34948"
DIV = LinearSegmentedColormap.from_list("d", ["#0d366b", BLUE, "#f0efec", RED, "#7a1a1a"])
plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "text.color": INK,
                     "axes.labelcolor": INK2, "axes.edgecolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
p = argparse.ArgumentParser()
p.add_argument("history", nargs="?", default="khinst_his.nc")
p.add_argument("movie", nargs="?", default="khinst_blowup.mp4")
p.add_argument("--wmax", type=float, default=0.6)
p.add_argument("--fps", type=int, default=10)
args = p.parse_args()

a = netCDF4.Dataset(args.history)
t = np.asarray(a["scrum_time"][:])
h = np.ma.filled(a["h"][1, 1:-1], 0)
zeta = np.ma.filled(a["zeta"][:, 1, 1:-1], np.nan)
w = np.ma.filled(a["w"][:, :, 1, 1:-1], np.nan)
nx, nz = h.size, w.shape[1] - 1
dx = 1.0 / float(a["pm"][1, 1])
x = (np.arange(nx) + 0.5) * dx
xe = np.arange(nx + 1) * dx
he = np.concatenate([[h[0]], 0.5 * (h[1:] + h[:-1]), [h[-1]]])
ze = np.linspace(-1, 0, nz + 1)[:, None] * he
zmax, wmax = np.nanmax(np.abs(zeta), axis=1), np.nanmax(np.abs(w), axis=(1, 2))

fig = plt.figure(figsize=(9, 9.5), layout="constrained")
gs = fig.add_gridspec(3, 1, height_ratios=[1.1, 3.2, 1.5])
az, aw, at = (fig.add_subplot(g) for g in gs)
line, = az.plot(x, zeta[0], color=BLUE, lw=2)
az.set(xlim=(0, xe[-1]), ylabel="surface (m)")
az.set_xticklabels([])
wc = 0.5 * (w[:, 1:] + w[:, :-1])
mesh = aw.pcolormesh(xe, ze, wc[0], cmap=DIV, vmin=-args.wmax, vmax=args.wmax, rasterized=True)
fig.colorbar(mesh, ax=aw, label="w (m/s)", extend="both")
aw.set(xlim=(0, xe[-1]), ylim=(-h.max(), 0), xlabel="x (m)", ylabel="z (m)")
at.semilogy(t[1:], np.maximum(zmax[1:], 1e-6), color=BLUE, lw=2, label="max |surface| (m)")
at.semilogy(t[1:], np.maximum(wmax[1:], 1e-6), color=RED, lw=2, label="max |w| (m/s)")
now = at.axvline(0, color=INK2, lw=1)
at.set(xlim=(t[0], t[-1]), xlabel="t (s)")
at.legend(frameon=False, loc="upper left")
for ax in (az, at):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
ttl = az.set_title("", loc="left")


def update(i):
    line.set_ydata(zeta[i])
    m = max(1.2 * np.nanmax(np.abs(zeta[i])), 1e-3)
    az.set_ylim(-m, m)
    mesh.set_array(wc[i])
    now.set_xdata([t[i], t[i]])
    ttl.set_text(f"t = {t[i]:.1f} s   (surface axis rescales every frame)")
    return line, mesh


FuncAnimation(fig, update, frames=len(t)).save(
    args.movie, dpi=100, writer=FFMpegWriter(fps=args.fps, codec="libx264",
    extra_args=["-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart"]))
picks = np.unique(np.linspace(0, len(t) - 1, 6).round().astype(int))
fig2, axs = plt.subplots(2, 6, figsize=(17, 6.2), layout="constrained", gridspec_kw={"height_ratios": [1, 2.2]})
for c, i in enumerate(picks):
    axs[0, c].plot(x, zeta[i], color=BLUE, lw=1.6)
    m = max(1.2 * np.nanmax(np.abs(zeta[i])), 1e-3)
    axs[0, c].set(ylim=(-m, m), xlim=(0, xe[-1]), title=f"t = {t[i]:.1f} s")
    axs[1, c].pcolormesh(xe, ze, wc[i], cmap=DIV, vmin=-args.wmax, vmax=args.wmax, rasterized=True)
    axs[1, c].set(xlabel="x (m)", ylim=(-h.max(), 0))
axs[0, 0].set_ylabel("surface (m)")
axs[1, 0].set_ylabel("z (m)")
fig2.savefig(args.movie.rsplit(".", 1)[0] + "_frames.png", dpi=110)
print(args.movie, len(t), "frames")
