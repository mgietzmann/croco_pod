"""Day-5 side by side: river_short (dx 1 km) vs river_hires_east (dx 500 m, dt 135 s).

Surface S, T, rho maps on stock x, and along-shore y-z sections (top 8 m) at the first water column and
5 km offshore: short i=9 (x 8.5 km) / i=14 (13.5 km), hires i=7 (8.25 km) / i=17 (13.25 km).
Shared colour limits from open-ocean cells of both runs. Prints the agreed day-5 numbers.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from netCDF4 import Dataset

RUNS = {
    "short, dx 1 km": dict(path="../river_short/river_his.nc", x0=0.0, i_ocean=9, sec=(9, 14)),
    "hires, dx 500 m": dict(path="river_his.nc", x0=5.0, i_ocean=7, sec=(7, 17)),
}
FIELDS = {"salt": ("S", "PSU", "Blues_r"), "temp": ("T", "°C", "Purples_r"),
          "rho": ("ρ − 1000", "kg m⁻³", "Greens")}
ZOOM_M = 8.0

for r in RUNS.values():
    nc = r["nc"] = Dataset(r["path"])
    r["mask"] = nc["mask_rho"][:].astype(bool)
    r["x"] = nc["x_rho"][:] / 1e3 + r["x0"]
    r["y"] = nc["y_rho"][:] / 1e3
    r["h"] = nc["h"][:]
    r["day"] = float(nc["scrum_time"][-1]) / 86400
    for v in FIELDS:
        a = np.ma.masked_array(nc[v][-1])
        a[:, ~r["mask"]] = np.ma.masked
        r[v] = a

lims = {v: (min(float(r[v][..., r["i_ocean"]:].min()) for r in RUNS.values()),
            max(float(r[v][..., r["i_ocean"]:].max()) for r in RUNS.values())) for v in FIELDS}


def z_rho(nc, zeta, h):
    hc, s, cs = float(nc["hc"][:]), nc["s_rho"][:][:, None], nc["Cs_rho"][:][:, None]
    z0 = hc * (s - cs) + cs * h[None, :]
    return z0 + zeta[None, :] * (1.0 + z0 / h[None, :])


fig, axes = plt.subplots(1, 6, figsize=(16, 6.5), layout="constrained", sharey=True)
for c, v in enumerate(FIELDS):
    lab, units, cmap = FIELDS[v]
    for k, (rn, r) in enumerate(RUNS.items()):
        ax = axes[2 * c + k]
        ax.set_facecolor("0.7")
        pc = ax.pcolormesh(r["x"], r["y"], r[v][-1], cmap=cmap, vmin=lims[v][0], vmax=lims[v][1],
                           shading="auto")
        ax.set_aspect("equal")
        ax.set_xlim(5, 30)
        ax.set_title(f"{lab}\n{rn}", fontsize=9)
        ax.set_xlabel("stock x [km]")
    fig.colorbar(pc, ax=axes[2 * c:2 * c + 2], label=f"{lab} [{units}]", extend="both",
                 location="bottom", shrink=0.8)
axes[0].set_ylabel("y [km]")
fig.suptitle("Surface, day 5: river_short vs river_hires_east")
fig.savefig("compare_short_surface_day5.png", dpi=120)
plt.close(fig)

rows = [(rn, i) for rn, r in RUNS.items() for i in r["sec"]]
fig, axes = plt.subplots(len(rows), 3, figsize=(15, 11), layout="constrained", sharex=True)
for row, (rn, i) in enumerate(rows):
    r = RUNS[rn]
    z = z_rho(r["nc"], r["nc"]["zeta"][-1, :, i], r["h"][:, i])
    yy = np.broadcast_to(r["y"][:, i], z.shape)
    for c, v in enumerate(FIELDS):
        lab, units, cmap = FIELDS[v]
        ax = axes[row, c]
        pc = ax.pcolormesh(yy, z, r[v][:, :, i], cmap=cmap, vmin=lims[v][0], vmax=lims[v][1],
                           shading="gouraud")
        ax.set_ylim(-ZOOM_M, 0.5)
        ax.set_title(f"{lab}, {rn}, x = {float(r['x'][0, i]):.2f} km", fontsize=9)
        if c == 0:
            ax.set_ylabel("z [m]")
        if row == len(rows) - 1:
            ax.set_xlabel("y [km] (along shore)")
        if row == 0:
            fig.colorbar(pc, ax=axes[:, c], label=f"{lab} [{units}]", extend="both", shrink=0.6)
fig.suptitle(f"Day 5: along-shore sections, top {ZOOM_M:.0f} m")
fig.savefig("compare_short_sections_day5.png", dpi=120)
plt.close(fig)

for rn, r in RUNS.items():
    oc = r["mask"].copy()
    oc[:, :r["i_ocean"]] = False
    S = np.ma.masked_array(r["nc"]["salt"][:])
    S[:, :, ~r["mask"]] = np.ma.masked
    print(f"{rn} (day {r['day']:.2f}): surface min S {float(r['salt'][-1][oc].min()):.2f}, "
          f"T {float(r['temp'][-1][oc].min()):.2f}, rho {float(r['rho'][-1][oc].min()):.2f}; "
          f"S max over run {float(S.max()):.3f}, cells S>36.01 at day 5 {int((S[-1] > 36.01).sum())}")
print("compare_short_surface_day5.png, compare_short_sections_day5.png")
