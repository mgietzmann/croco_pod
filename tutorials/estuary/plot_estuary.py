"""Agreed outputs for the ESTUARY test case (see NOTES.md).

1. estuary_zeta.mp4:     sea level (map view); dry cells (h + zeta <= Dcrit) in tan, masked cells in grey.
2. estuary_surf_salt.mp4: surface S with depth-averaged current arrows; dry cells in tan.
3. estuary_section.mp4:  x-z section of S and u along the centre line (j = 45); dry columns blank.
The domain is 120 km x 9 km, so map panels are stretched in y (not equal aspect).
Colour limits fixed over the run.

Usage: python plot_estuary.py [estuary_his.nc]
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FFMpegWriter
from matplotlib.colors import ListedColormap
from netCDF4 import Dataset

FILE = sys.argv[1] if len(sys.argv) > 1 else "estuary_his.nc"
JSEC = 45
ARROW_STEP = (6, 6)  # (j, i) subsampling for arrows

nc = Dataset(FILE)
t_h = nc["scrum_time"][:] / 3600.0
x = nc["x_rho"][:] / 1e3
y = nc["y_rho"][:] / 1e3
h = nc["h"][:]
mask = nc["mask_rho"][:].astype(bool)
dcrit = float(nc["Dcrit"][:])
hc = float(nc["hc"][:])
s_r, cs_r = nc["s_rho"][:], nc["Cs_rho"][:]
assert int(nc["Vtransform"][:]) == 2, "z below assumes Vtransform = 2"

zeta = nc["zeta"][:]
dry = (h[None] + zeta) <= dcrit * 1.01
salt_s = nc["salt"][:, -1]
tan = ListedColormap(["#d9c79e"])
grey = ListedColormap(["0.6"])


def overlays(ax, n):
    ax.pcolormesh(x, y, np.ma.masked_where(~(dry[n] & mask), np.ones_like(h)), cmap=tan, shading="auto")
    ax.pcolormesh(x, y, np.ma.masked_where(mask, np.ones_like(h)), cmap=grey, shading="auto")


def u_rho_bar(n):
    ub, vb = nc["ubar"][n], nc["vbar"][n]
    ur = np.zeros(h.shape)
    vr = np.zeros(h.shape)
    ur[:, 1:-1] = 0.5 * (ub[:, :-1] + ub[:, 1:])
    vr[1:-1, :] = 0.5 * (vb[:-1, :] + vb[1:, :])
    keep = mask & ~dry[n]
    return np.where(keep, ur, np.nan), np.where(keep, vr, np.nan)


def movie(name, draw, figsize):
    fig, ax = plt.subplots(figsize=figsize, layout="constrained")
    writer = FFMpegWriter(fps=8)
    state = {}
    with writer.saving(fig, name, dpi=100):
        for n in range(len(t_h)):
            fig.clf()
            draw(fig, n, state)
            writer.grab_frame()
    plt.close(fig)
    print(name)


# 1. zeta
zlim = float(np.abs(np.where(mask & ~dry, zeta, 0)).max())


def draw_zeta(fig, n, state):
    ax = fig.add_subplot(111)
    zm = np.ma.masked_where(~mask | dry[n], zeta[n])
    pc = ax.pcolormesh(x, y, zm, cmap="RdBu_r", vmin=-zlim, vmax=zlim, shading="auto")
    overlays(ax, n)
    fig.colorbar(pc, ax=ax, label="zeta [m]")
    ax.set_xlabel("x [km]")
    ax.set_ylabel("y [km]")
    ax.set_title(f"Sea level, t = {t_h[n]:.2f} h (tan: dry, grey: land mask)")


# 2. surface S + depth-averaged arrows
smax = float(np.where(mask, salt_s, 0).max())
ub_all = [u_rho_bar(n) for n in range(len(t_h))]
spmax = float(np.nanmax([np.nanmax(np.hypot(*uv)) for uv in ub_all]))
sj, si = ARROW_STEP


def draw_salt(fig, n, state):
    ax = fig.add_subplot(111)
    sm = np.ma.masked_where(~mask | dry[n], salt_s[n])
    pc = ax.pcolormesh(x, y, sm, cmap="Blues_r", vmin=0, vmax=smax, shading="auto")
    overlays(ax, n)
    ur, vr = ub_all[n]
    ax.quiver(x[::sj, ::si], y[::sj, ::si], ur[::sj, ::si], vr[::sj, ::si], color="k",
              scale=spmax * 40, width=0.0015)
    fig.colorbar(pc, ax=ax, label="surface S [PSU]")
    ax.set_xlabel("x [km]")
    ax.set_ylabel("y [km]")
    ax.set_title(f"Surface salinity + depth-averaged current (max {spmax:.2f} m/s over run), "
                 f"t = {t_h[n]:.2f} h")


# 3. x-z section along j = JSEC
hs = h[JSEC]
xs = x[JSEC]


def z_sec(n):
    z0 = (hc * s_r[:, None] + cs_r[:, None] * hs[None, :]) / (hc + hs[None, :])
    return zeta[n, JSEC][None, :] + (zeta[n, JSEC][None, :] + hs[None, :]) * z0


u_sec = nc["u"][:, :, JSEC, :]
u_r = np.zeros((len(t_h), len(s_r), len(hs)))
u_r[:, :, 1:-1] = 0.5 * (u_sec[:, :, :-1] + u_sec[:, :, 1:])
wet_sec = mask[JSEC][None, None, :] & ~dry[:, JSEC][:, None, :]
ulim = float(np.abs(np.where(wet_sec, u_r, 0)).max())
s_sec = nc["salt"][:, :, JSEC, :]


def draw_section(fig, n, state):
    axs = fig.subplots(2, 1, sharex=True)
    z = z_sec(n)
    xx = np.broadcast_to(xs, z.shape)
    keep = np.broadcast_to(wet_sec[n, 0], z.shape)
    p0 = axs[0].pcolormesh(xx, z, np.ma.masked_where(~keep, s_sec[n]), cmap="Blues_r", vmin=0,
                           vmax=smax, shading="gouraud")
    p1 = axs[1].pcolormesh(xx, z, np.ma.masked_where(~keep, u_r[n]), cmap="RdBu_r", vmin=-ulim,
                           vmax=ulim, shading="gouraud")
    for ax, p, lab in ((axs[0], p0, "S [PSU]"), (axs[1], p1, "u [m/s] (+ east, upstream)")):
        ax.fill_between(xs, -hs, -25, color="0.6")
        ax.set_ylim(-21, 2.5)
        ax.set_ylabel("z [m]")
        fig.colorbar(p, ax=ax, label=lab)
    axs[1].set_xlabel("x [km]")
    axs[0].set_title(f"Centre line j = {JSEC}: salinity (top), u (bottom), t = {t_h[n]:.2f} h")


if __name__ == "__main__":
    movie("estuary_zeta.mp4", draw_zeta, (14, 3.6))
    movie("estuary_surf_salt.mp4", draw_salt, (14, 3.6))
    movie("estuary_section.mp4", draw_section, (14, 6))
