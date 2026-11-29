"""Agreed outputs, river_hires_east (copy of ../river/plot_river_outputs.py with this grid's indices).

1-3: movies of surface salinity, temperature and density (anomaly, rho - 1000).
4:   along-shore y-z sections of S, T, rho at fixed x (i = 9, first water column
     outside the land strip, and i = 14, 5 km offshore), as a movie plus a day-5 still.

Usage: python plot_river_outputs.py [river_his.nc]
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FFMpegWriter
from netCDF4 import Dataset

FILE = sys.argv[1] if len(sys.argv) > 1 else "river_his.nc"
SECTION_I = {"mouth (i=7, x=8.25 km)": 7, "5 km offshore (i=17, x=13.25 km)": 17}
MOUTH_J = (80, 120)  # upper rows of the two 2-cell channels

FIELDS = {
    "salt": ("Salinity", "PSU", "Blues_r"),
    "temp": ("Temperature", "°C", "Purples_r"),
    "rho": ("Density anomaly ρ − 1000", "kg m⁻³", "Greens"),
}

nc = Dataset(FILE)
t_days = nc["scrum_time"][:] / 86400.0
x = nc["x_rho"][:] / 1e3 + 5.0  # stock x: this box starts at stock x = 5 km
y = nc["y_rho"][:] / 1e3
h = nc["h"][:]
mask = nc["mask_rho"][:].astype(bool)
hc = float(nc["hc"][:])
s_rho = nc["s_rho"][:]
cs_r = nc["Cs_rho"][:]
assert int(nc["Vtransform"][:]) == 1, "z_r below assumes Vtransform = 1"

data = {v: np.ma.masked_array(nc[v][:]) for v in FIELDS}
for v in data:
    data[v][:, :, ~mask] = np.ma.masked

# Fixed colour limits over all times, from open-ocean cells only (i >= 9): the channels
# carved through the land strip hold much fresher water and would wash out the plume.
# Channel values outside the range saturate (colourbar extend="min"/"max").
OCEAN_I0 = 7
ZOOM_M = 8.0  # sections show the top ZOOM_M metres; below that the water stays at its initial state
lims = {v: (float(data[v][..., OCEAN_I0:].min()), float(data[v][..., OCEAN_I0:].max()))
        for v in FIELDS}


def z_rho(zeta_slice, h_slice):
    """Vtransform 1: z = z0 + zeta (1 + z0/h), z0 = hc (s - Cs) + Cs h. Returns (N, len)."""
    z0 = hc * (s_rho[:, None] - cs_r[:, None]) + cs_r[:, None] * h_slice[None, :]
    return z0 + zeta_slice[None, :] * (1.0 + z0 / h_slice[None, :])


def surface_movie(var):
    title, units, cmap = FIELDS[var]
    fig, ax = plt.subplots(figsize=(5, 7), layout="constrained")
    writer = FFMpegWriter(fps=4)
    with writer.saving(fig, f"surface_{var}.mp4", dpi=120):
        for n, td in enumerate(t_days):
            ax.clear()
            ax.set_facecolor("0.7")  # land
            pc = ax.pcolormesh(x, y, data[var][n, -1], cmap=cmap, vmin=lims[var][0],
                               vmax=lims[var][1], shading="auto")
            ax.contour(x, y, np.where(mask, h, np.nan), levels=[25, 50, 100],
                       colors="0.5", linewidths=0.6)
            for i in SECTION_I.values():
                ax.axvline(x[0, i], color="0.2", lw=0.8, ls="--")
            ax.set_aspect("equal")
            ax.set_xlabel("stock x [km]")
            ax.set_ylabel("y [km]")
            ax.set_title(f"Surface {title.lower()}, day {td:.2f}")
            if n == 0:
                fig.colorbar(pc, ax=ax, label=f"{title} [{units}]", shrink=0.8, extend="both")
            writer.grab_frame()
    plt.close(fig)


def draw_sections(fig, axes, n):
    for r, (label, i) in enumerate(SECTION_I.items()):
        z = z_rho(nc["zeta"][n, :, i], h[:, i])
        yy = np.broadcast_to(y[:, i], z.shape)
        for c, var in enumerate(FIELDS):
            ax = axes[r, c]
            ax.clear()
            title, units, cmap = FIELDS[var]
            pc = ax.pcolormesh(yy, z, data[var][n, :, :, i], cmap=cmap,
                               vmin=lims[var][0], vmax=lims[var][1], shading="gouraud")
            for j in MOUTH_J:
                ax.axvline(y[j, 0], color="0.2", lw=0.6, ls=":")
            ax.set_ylim(-ZOOM_M, 0.5)
            ax.set_title(f"{title}, {label}", fontsize=9)
            if r == 1:
                ax.set_xlabel("y [km] (along shore)")
            if c == 0:
                ax.set_ylabel("z [m]")
            if n == 0 or not hasattr(ax, "_cb"):
                ax._cb = fig.colorbar(pc, ax=ax, label=units, extend="both")
    fig.suptitle(f"Along-shore sections, top {ZOOM_M:.0f} m, day {t_days[n]:.2f} "
                 "(dotted: mouth rows j=80, 120; grey land in maps)")


def section_outputs():
    fig, axes = plt.subplots(2, 3, figsize=(15, 6.5), layout="constrained")
    writer = FFMpegWriter(fps=4)
    with writer.saving(fig, "sections_yz.mp4", dpi=110):
        for n in range(len(t_days)):
            draw_sections(fig, axes, n)
            writer.grab_frame()
    fig.savefig("sections_yz_day5.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    for v in FIELDS:
        surface_movie(v)
        print(f"surface_{v}.mp4  limits {lims[v][0]:.3f} .. {lims[v][1]:.3f}")
    section_outputs()
    print("sections_yz.mp4, sections_yz_day5.png")
