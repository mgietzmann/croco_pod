"""Month-mean temperature at the surface and at 50 m depth, April 2022 (04c + 04d daily averages, Apr 1-29).

T at 50 m: the month-mean T on the s-levels, interpolated linearly in z to 50 m below the mean sea surface
(z of the levels from the month-mean zeta). Cells shallower than 50 m are left grey. Cells dry in more than
10 % of the hours are left out, as in cook_stratification.py.

Usage: python temp_maps.py -> temp_maps.png, temp_maps.txt
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

import cook_stratification as cs

HERE = Path(__file__).resolve().parent
DEPTH = 50.0


def main():
    with netCDF4.Dataset(cs.GRID) as g:
        g.set_auto_mask(False)
        lat, lon, h, mask = g["lat_rho"][:], g["lon_rho"][:], g["h"][:], g["mask_rho"][:] > 0
    Tsum, Zsum, n, ndry, nh = 0.0, 0.0, 0, 0, 0
    for run in cs.RUNS:
        with netCDF4.Dataset(run / "croco_avg.nc") as d:
            d.set_auto_mask(False)
            hc, cs_r = float(d["hc"][:]), np.asarray(d["Cs_rho"][:], dtype=float)
            for k in range(d["temp"].shape[0]):
                Tsum = Tsum + cs.clean(d["temp"][k])
                Zsum = Zsum + cs.clean(d["zeta"][k])
                n += 1
        with netCDF4.Dataset(run / "croco_surf.nc") as d:
            d.set_auto_mask(False)
            ndry = ndry + (np.abs(d["salt"][:]) > 900).sum(axis=0)
            nh += d["salt"].shape[0]
    out = ~mask | (ndry / nh > 0.1)
    T, zeta = Tsum / n, Zsum / n
    z = cs.z_rho({"hc": hc, "cs_r": cs_r}, zeta, h)  # (N, y, x), bottom first
    sst = np.where(out, np.nan, T[-1])
    t50 = np.full(h.shape, np.nan)
    deep = ~out & (h > DEPTH)
    jj, ii = np.where(deep)
    for j, i in zip(jj, ii):
        t50[j, i] = np.interp(-DEPTH, z[:, j, i], T[:, j, i])  # z increases bottom -> surface

    L = [f"April 2022 month mean ({n} daily means, {' + '.join(r.name for r in cs.RUNS)})",
         f"surface T: {np.nanmin(sst):.2f} to {np.nanmax(sst):.2f} C, median {np.nanmedian(sst):.2f}",
         f"T at {DEPTH:g} m: {np.nanmin(t50):.2f} to {np.nanmax(t50):.2f} C, median {np.nanmedian(t50):.2f} "
         f"({deep.sum()} cells deeper than {DEPTH:g} m)",
         f"surface - {DEPTH:g} m where both exist: median {np.nanmedian(sst - t50):+.2f}, "
         f"5-95 % {np.nanpercentile(sst - t50, 5):+.2f} to {np.nanpercentile(sst - t50, 95):+.2f} C"]
    text = "\n".join(L)
    (HERE / "temp_maps.txt").write_text(text + "\n")
    print(text)

    vmin, vmax = np.floor(np.nanmin(sst)) + 0.5 * (np.nanmin(sst) % 1 >= 0.5), np.ceil(np.nanmax(t50))  # full SST range
    hw = np.where(mask, h, np.nan)
    fig, axs = plt.subplots(1, 2, figsize=(16, 8.5), constrained_layout=True)
    for ax, field, title in ((axs[0], sst, "surface"), (axs[1], t50, f"{DEPTH:g} m")):
        pc = ax.pcolormesh(lon, lat, field, cmap="RdYlBu_r", vmin=vmin, vmax=vmax, shading="auto")
        ax.contour(lon, lat, field, np.arange(vmin, vmax + 0.1, 1.0), colors="k", linewidths=0.3)
        ax.contour(lon, lat, hw, [50, 200], colors=["0.35", "0.1"], linewidths=[0.6, 0.9], linestyles=["--", "-"])
        ax.set_facecolor("0.8")
        ax.set_xlim(lon.min(), lon.max())
        ax.set_ylim(lat.min(), lat.max())
        ax.set_aspect(1 / np.cos(np.radians(lat.mean())))
        ax.set_title(f"Temperature at {title}, month mean Apr 1-29, 2022 [°C]")
    fig.colorbar(pc, ax=axs, shrink=0.75, label="°C")
    fig.suptitle("April 2022, 2 km gulf model. Thin black: 1 °C isotherms. Dashed grey: 50 m isobath "
                 "(grey area at 50 m: shallower). Black: 200 m (shelf break).")
    fig.savefig(HERE / "temp_maps.png", dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    main()
