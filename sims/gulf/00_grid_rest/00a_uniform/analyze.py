"""Agreed 00a numbers and figures from croco_his.nc.

Numbers (analysis.txt): max |u|, |v|, |ubar|, |vbar|, change of zeta, vertical Courant number
(omega dt / Hz), wind stress, each with time and place. Dry cells are written as +-999
(ZETA_DRY_IO / FILLVAL) and are left out.
Figures: analysis_timeseries.png (max |u| and |ubar| vs time), analysis_map.png (max |u| over
the water column at the last output). Usage: python analyze.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

HERE = Path(__file__).resolve().parent
DT = 240.0  # croco.in
SIG = {"N": 40, "theta_s": 7.0, "theta_b": 2.0, "hc": 200.0}  # croco.in S-coord
DRY = 998.0  # |value| at or above this is the dry-cell fill value


def csf(sc, ts, tb):
    """CROCO set_scoord.F, NEW_S_COORD."""
    c = (1 - np.cosh(ts * sc)) / (np.cosh(ts) - 1)
    return (np.exp(tb * c) - 1) / (1 - np.exp(-tb))


def layer_thickness(h, zeta):
    """Hz (N, ny, nx): CROCO NEW_S_COORD, z = zeta + (zeta + h) * z0 / h."""
    n, hc = SIG["N"], SIG["hc"]
    sc = (np.arange(n + 1) - n) / n
    cs = csf(sc, SIG["theta_s"], SIG["theta_b"])[:, None, None]
    z0 = (hc * sc[:, None, None] + h * cs) / (hc + h)
    return np.diff(zeta + (zeta + h) * z0, axis=0)


def clean(x):
    """Dry-cell fill (|x| >= 998) -> NaN."""
    x = np.ma.filled(x.astype(np.float64), np.nan)
    x[np.abs(x) >= DRY] = np.nan
    return x


def at_max(a, lon, lat, times):
    """Max |a| over (time, ..., y, x): value, time, lon, lat."""
    a = np.nan_to_num(np.abs(a))
    idx = np.unravel_index(np.argmax(a), a.shape)
    j, i = min(idx[-2], lon.shape[0] - 1), min(idx[-1], lon.shape[1] - 1)
    return a[idx], times[idx[0]], lon[j, i], lat[j, i]


def vertical_courant(nc, h, mask, zeta):
    """Max over the run of |omega| dt / Hz at layer faces, and where."""
    best = (0.0, 0, 0, 0)
    for k in range(zeta.shape[0]):
        hz = layer_thickness(h, np.nan_to_num(zeta[k]))
        face = np.concatenate([hz[:1], 0.5 * (hz[1:] + hz[:-1]), hz[-1:]], axis=0)
        c = np.where(mask, np.abs(np.nan_to_num(clean(nc["omega"][k]))) * DT / face, 0.0)
        if c.max() > best[0]:
            _, j, i = np.unravel_index(np.argmax(c), c.shape)
            best = (c.max(), k, j, i)
    return best


def main() -> None:
    with (
        netCDF4.Dataset(HERE / "croco_his.nc") as nc,
        netCDF4.Dataset(HERE.parent / "croco_grd.nc") as g,
    ):
        nc.set_auto_mask(False)  # the file declares _FillValue = 0: exact zeros would read as missing
        times = (nc["time"][:] - nc["time"][0]) / 3600.0
        lon, lat = g["lon_rho"][:], g["lat_rho"][:]
        h, mask = g["h"][:], g["mask_rho"][:] > 0.5
        zeta = clean(nc["zeta"][:])
        u, ubar = clean(nc["u"][:]), clean(nc["ubar"][:])
        lines = []
        for name, arr in (
            ("u", u),
            ("v", clean(nc["v"][:])),
            ("ubar", ubar),
            ("vbar", clean(nc["vbar"][:])),
        ):
            m, t, lo, la = at_max(arr, lon, lat, times)
            lines.append(f"max |{name}| {m:.3e} m/s at t = {t:.0f} h, {lo:.2f}E {la:.2f}N")
        m, t, lo, la = at_max(np.where(mask, zeta - zeta[0], np.nan), lon, lat, times)
        lines.append(
            f"max |zeta - zeta(t=0)| on wet cells {m:.3e} m at t = {t:.0f} h, {lo:.2f}E {la:.2f}N"
        )
        c, k, j, i = vertical_courant(nc, h, mask, zeta)
        lines.append(
            f"max vertical Courant |omega| dt / Hz {c:.3e} at t = {times[k]:.0f} h, "
            f"{lon[j, i]:.2f}E {lat[j, i]:.2f}N (h = {h[j, i]:.0f} m)"
        )
        if "sustr" in nc.variables:
            ws = np.nanmax(np.abs(clean(nc["sustr"][:]))), np.nanmax(np.abs(clean(nc["svstr"][:])))
            lines.append(f"max |wind stress| sustr {ws[0]:.3e}, svstr {ws[1]:.3e} N/m2")
        elif "wstr" in nc.variables:
            lines.append(
                f"max wind stress magnitude {np.nanmax(np.abs(clean(nc['wstr'][:]))):.3e} N/m2"
            )
        umax = np.nanmax(np.abs(u), axis=(1, 2, 3))
        ubmax = np.nanmax(np.abs(ubar), axis=(1, 2))
        lines.append("max |u| per hour (mm/s): " + " ".join(f"{1e3 * x:.2f}" for x in umax))
        last = np.nanmax(np.abs(u[-1]), axis=0)
    (HERE / "analysis.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(times, 1e3 * umax, "o-", label="max |u| (3D)")
    ax.plot(times, 1e3 * ubmax, "s-", label="max |ubar| (depth-averaged)")
    ax.set_xlabel("time (h)")
    ax.set_ylabel("mm/s")
    ax.legend()
    ax.set_title(f"{HERE.name}: max |u| and |ubar| vs time")
    fig.tight_layout()
    fig.savefig(HERE / "analysis_timeseries.png", dpi=120)
    plt.close(fig)

    lonu, latu = 0.5 * (lon[:, 1:] + lon[:, :-1]), 0.5 * (lat[:, 1:] + lat[:, :-1])
    fig, ax = plt.subplots(figsize=(8, 8))
    im = ax.pcolormesh(lonu, latu, 1e3 * last, shading="auto", cmap="magma")
    ax.contour(lon, lat, h, levels=[200, 1000, 3000], colors="w", linewidths=0.4)
    ax.contour(lon, lat, mask.astype(float), levels=[0.5], colors="c", linewidths=0.6)
    fig.colorbar(im, ax=ax, label="max |u| over depth (mm/s)")
    ax.set_title(f"{HERE.name}: max |u| at t = {times[-1]:.0f} h (white: 200, 1000, 3000 m)")
    ax.set_aspect(1 / np.cos(np.deg2rad(58)))
    fig.tight_layout()
    fig.savefig(HERE / "analysis_map.png", dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    main()
