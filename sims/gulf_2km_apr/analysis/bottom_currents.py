"""Month-mean current in the bottom 25 m (or the top 50 m, --top) over the bathymetry, April 2022 (04c + 04d daily
averages, Apr 1-29).

Mean of the daily averages (tides averaged out) of u, v; each column averaged over the part of the water
column within BOTTOM m of the sea floor (--top: within TOP m of the surface), weighted by layer thickness (layers cut at the BOTTOM m line count
with the part inside). Layer interfaces from NEW_S_COORD with the month-mean zeta. Grid angle is 0 (u east,
v north). Where the water is shallower than BOTTOM m this is the depth mean. Cells dry > 10 % of the hours
are left out.

Map: bathymetry (log colour) with arrows every STRIDE cells, coloured by speed; a Cook Inlet zoom beside it.
Usage: python bottom_currents.py -> bottom_currents.png, bottom_currents.txt
       python bottom_currents.py --top -> top_currents.png, top_currents.txt
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

import cook_stratification as cs

HERE = Path(__file__).resolve().parent
BOTTOM = 25.0  # [m] above the sea floor
TOP = 50.0  # [m] below the surface (--top)
STRIDE = 8  # arrows every STRIDE cells (whole grid); zoom uses STRIDE // 2
ZOOM = (-154.5, -149.0, 58.8, 61.6)  # Cook Inlet


def z_w(hc, cs_w, zeta, h):
    n = len(cs_w) - 1
    sc = (np.arange(n + 1) - n) / n
    z0 = (hc * sc[:, None, None] + h * cs_w[:, None, None]) / (hc + h)
    return zeta + (zeta + h) * z0  # (N + 1, y, x), bottom first


def compute(top=False):
    """Month-mean current at rho points in the bottom BOTTOM m (top=True: the top TOP m):
    dict with lat, lon, h, mask, out, ub, vb, spd, n."""
    with netCDF4.Dataset(cs.GRID) as g:
        g.set_auto_mask(False)
        lat, lon, h, mask = g["lat_rho"][:], g["lon_rho"][:], g["h"][:], g["mask_rho"][:] > 0
    U, V, Z, n, ndry, nh = 0.0, 0.0, 0.0, 0, 0, 0
    for run in cs.RUNS:
        with netCDF4.Dataset(run / "croco_avg.nc") as d:
            d.set_auto_mask(False)
            hc, cs_w = float(d["hc"][:]), np.asarray(d["Cs_w"][:], dtype=float)
            for k in range(d["u"].shape[0]):
                U = U + np.nan_to_num(cs.clean(d["u"][k]))
                V = V + np.nan_to_num(cs.clean(d["v"][k]))
                Z = Z + np.nan_to_num(cs.clean(d["zeta"][k]))
                n += 1
        with netCDF4.Dataset(run / "croco_surf.nc") as d:
            d.set_auto_mask(False)
            ndry = ndry + (np.abs(d["salt"][:]) > 900).sum(axis=0)
            nh += d["salt"].shape[0]
    U, V, Z = U / n, V / n, Z / n
    out = ~mask | (ndry / nh > 0.1)
    # u, v to rho points (interior), N levels
    ur = np.full((U.shape[0],) + h.shape, np.nan)
    vr = np.full_like(ur, np.nan)
    ur[:, :, 1:-1] = 0.5 * (U[:, :, 1:] + U[:, :, :-1])
    vr[:, 1:-1, :] = 0.5 * (V[:, 1:, :] + V[:, :-1, :])
    zw = z_w(hc, cs_w, Z, h)
    if top:
        below = zw[-1] - zw  # depth of each interface below the surface
        lo, hi = np.minimum(below[1:], TOP), np.minimum(below[:-1], TOP)
    else:
        above = zw - zw[0]  # height of each interface above the sea floor
        lo, hi = np.minimum(above[:-1], BOTTOM), np.minimum(above[1:], BOTTOM)
    w = np.clip(hi - lo, 0, None)  # thickness of each layer inside the layer of interest
    ws = w.sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        ub = (w * ur).sum(axis=0) / ws
        vb = (w * vr).sum(axis=0) / ws
    ub[out], vb[out] = np.nan, np.nan
    spd = np.hypot(ub, vb)
    return dict(lat=lat, lon=lon, h=h, mask=mask, out=out, ub=ub, vb=vb, spd=spd, n=n)


def main():
    top = "--top" in sys.argv[1:]
    R = compute(top)
    what = f"top {TOP:g} m" if top else f"bottom {BOTTOM:g} m"
    stem = "top_currents" if top else "bottom_currents"
    lat, lon, h, mask, out, ub, vb, spd, n = (R[k] for k in ("lat", "lon", "h", "mask", "out", "ub", "vb", "spd", "n"))
    shelf = ~out & (h <= 200) & np.isfinite(spd)
    L = [f"{what.capitalize()} month-mean current, April 2022 ({n} daily means, {' + '.join(r.name for r in cs.RUNS)})",
         f"speed, all wet cells: median {np.nanmedian(spd) * 100:.1f} cm/s, 95 % {np.nanpercentile(spd, 95) * 100:.1f}, "
         f"max {np.nanmax(spd) * 100:.1f}",
         f"speed, shelf (h <= 200 m): median {np.median(spd[shelf]) * 100:.1f} cm/s, "
         f"95 % {np.percentile(spd[shelf], 95) * 100:.1f}"]
    j, i = np.unravel_index(np.nanargmax(spd), spd.shape)
    L.append(f"fastest: {spd[j, i] * 100:.1f} cm/s at {lat[j, i]:.2f}N {-lon[j, i]:.2f}W, h {h[j, i]:.0f} m")
    text = "\n".join(L)
    (HERE / f"{stem}.txt").write_text(text + "\n")
    print(text)

    vmax_s = float(np.ceil(np.nanpercentile(spd, 99) * 20) / 20)  # to 5 cm/s
    hw = np.where(mask, h, np.nan)
    fig, axs = plt.subplots(1, 2, figsize=(20, 9.5), constrained_layout=True,
                            gridspec_kw={"width_ratios": [1.15, 1]})
    for ax, box, stride, scale in ((axs[0], None, STRIDE, 1.5), (axs[1], ZOOM, max(STRIDE // 2, 1), 1.3)):
        ax.set_facecolor("0.8")
        pb = ax.pcolormesh(lon, lat, hw, cmap="Blues", norm=mcolors.LogNorm(10, 5000), shading="auto")
        ax.contour(lon, lat, hw, [50, 100, 200, 1000], colors="0.35", linewidths=0.4)
        s = (slice(None, None, stride), slice(None, None, stride))
        # arrow length: direction with length ~ sqrt(speed) so slow shelf flow stays visible; colour = speed
        with np.errstate(invalid="ignore", divide="ignore"):
            f = np.sqrt(spd[s]) / spd[s]
        q = ax.quiver(lon[s], lat[s], ub[s] * f, vb[s] * f * 1.0, spd[s] * 100, cmap="inferno_r",
                      clim=(0, vmax_s * 100), scale=scale * 10, scale_units="width", width=0.0018,
                      headwidth=3, headlength=3.5, headaxislength=3)
        b = box or (lon.min(), lon.max(), lat.min(), lat.max())
        ax.set_xlim(b[0], b[1])
        ax.set_ylim(b[2], b[3])
        ax.set_aspect(1 / np.cos(np.radians(0.5 * (b[2] + b[3]))))
        ax.set_title(("Whole grid" if box is None else "Cook Inlet") + f", arrows every {stride} cells "
                     f"({stride * 2} km)", fontsize=10)
    fig.colorbar(pb, ax=axs[0], shrink=0.6, label="depth [m] (log)", location="left")
    fig.colorbar(q, ax=axs, shrink=0.6, label=f"{what} speed [cm/s]")
    fig.suptitle(f"Month-mean current in the {what} (tides averaged out), April 1-29 2022, over the "
                 "bathymetry. Arrow colour = speed; arrow length ~ √speed (direction readable where slow). "
                 "Grey lines: 50/100/200/1000 m.", fontsize=11)
    fig.savefig(HERE / f"{stem}.png", dpi=95)
    plt.close(fig)


if __name__ == "__main__":
    main()
