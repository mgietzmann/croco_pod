"""Agreed outputs for the COASTAL (Vilaine) test case (see NOTES.md).

1. coastal_zeta.mp4:      sea level map; dry cells (written as -999 with ZETA_DRY_IO / FILLVAL) in tan,
                          land mask in grey.
2. coastal_surf_salt.mp4: surface S with depth-averaged current arrows (rotated from grid to east/north
                          with `angle`); dry cells in tan.
Colour limits fixed over the run. Map aspect set by cos(mean latitude).

Usage: python plot_coastal.py [croco_his.nc]
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FFMpegWriter
from matplotlib.colors import ListedColormap
from netCDF4 import Dataset

FILE = sys.argv[1] if len(sys.argv) > 1 else "croco_his.nc"
FILL = -998.0  # values at or below this are fill (dry)
STEP = 5  # arrow subsampling

nc = Dataset(FILE)
nc.set_auto_mask(False)
t_h = (nc["scrum_time"][:] - nc["scrum_time"][0]) / 3600.0
lon, lat = nc["lon_rho"][:], nc["lat_rho"][:]
mask = nc["mask_rho"][:].astype(bool)
ang = nc["angle"][:]
zeta = nc["zeta"][:]
dry = mask[None] & (zeta <= FILL)
salt = nc["salt"][:, -1]
aspect = 1.0 / np.cos(np.deg2rad(lat.mean()))
tan = ListedColormap(["#d9c79e"])
grey = ListedColormap(["0.6"])
one = np.ones_like(lon)


def base(ax, n):
    ax.pcolormesh(lon, lat, np.ma.masked_where(~dry[n], one), cmap=tan, shading="auto")
    ax.pcolormesh(lon, lat, np.ma.masked_where(mask, one), cmap=grey, shading="auto")
    ax.set_aspect(aspect)
    ax.set_xlabel("longitude [°E]")
    ax.set_ylabel("latitude [°N]")


def uv_east_north(n):
    ub, vb = nc["ubar"][n], nc["vbar"][n]
    ub = np.where(np.abs(ub) > 900, 0, ub)
    vb = np.where(np.abs(vb) > 900, 0, vb)
    ur = np.zeros(lon.shape)
    vr = np.zeros(lon.shape)
    ur[:, 1:-1] = 0.5 * (ub[:, :-1] + ub[:, 1:])
    vr[1:-1, :] = 0.5 * (vb[:-1, :] + vb[1:, :])
    ue = ur * np.cos(ang) - vr * np.sin(ang)
    vn = ur * np.sin(ang) + vr * np.cos(ang)
    keep = mask & ~dry[n]
    return np.where(keep, ue, np.nan), np.where(keep, vn, np.nan)


wet = mask[None] & ~dry
zlim = float(np.abs(np.where(wet, zeta, 0)).max())
smin = float(np.where(wet, salt, 99).min())
smax = float(np.where(wet, salt, -99).max())
uv = [uv_east_north(n) for n in range(len(t_h))]
spmax = float(np.nanmax([np.nanmax(np.hypot(*a)) for a in uv]))


def movie(name, draw):
    fig = plt.figure(figsize=(11, 6.5), layout="constrained")
    writer = FFMpegWriter(fps=3)
    with writer.saving(fig, name, dpi=100):
        for n in range(len(t_h)):
            fig.clf()
            draw(fig, n)
            writer.grab_frame()
    plt.close(fig)
    print(name)


def draw_zeta(fig, n):
    ax = fig.add_subplot(111)
    pc = ax.pcolormesh(lon, lat, np.ma.masked_where(~wet[n], zeta[n]), cmap="RdBu_r", vmin=-zlim,
                       vmax=zlim, shading="auto")
    base(ax, n)
    fig.colorbar(pc, ax=ax, label="zeta [m]", shrink=0.8)
    ax.set_title(f"Sea level, t = {t_h[n]:.0f} h after 2015-01-01 00:00 (tan: dry, grey: land)")


def draw_salt(fig, n):
    ax = fig.add_subplot(111)
    pc = ax.pcolormesh(lon, lat, np.ma.masked_where(~wet[n], salt[n]), cmap="Blues_r", vmin=smin,
                       vmax=smax, shading="auto")
    base(ax, n)
    ue, vn = uv[n]
    s = slice(None, None, STEP)
    ax.quiver(lon[s, s], lat[s, s], ue[s, s], vn[s, s] * aspect, color="k", scale=spmax * 25,
              width=0.0018)
    fig.colorbar(pc, ax=ax, label="surface S [PSU]", shrink=0.8)
    ax.set_title(f"Surface salinity + depth-averaged current (max {spmax:.2f} m/s over run), "
                 f"t = {t_h[n]:.0f} h")


if __name__ == "__main__":
    movie("coastal_zeta.mp4", draw_zeta)
    movie("coastal_surf_salt.mp4", draw_salt)
