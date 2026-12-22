"""Figures and numbers for croco_grd.nc: h, mask, rx0, rx1, hraw - h, and close-ups of the flats.

rx0 = |h1 - h2| / (h1 + h2) between neighbouring wet cells, on the final h (both h > 0).
rx1 (Haney number) uses the sigma levels of grid.ini (CROCO NEW_S_COORD, zeta = 0), cells with
h > 1 m. Usage: python plot_grid.py  -> grid_*.png, grid_report.txt
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

sys.path.insert(0, os.path.join(os.environ["PYTOOLS_DIR"], "prepro"))
from Modules.config_tools import load_ini

HERE = Path(__file__).resolve().parent
ZOOMS = {
    "sitka_sound": (-136.0, -135.0, 56.8, 57.4),
    "clarence_strait": (-133.5, -131.0, 54.6, 56.4),
    "dixon_hecate": (-133.5, -130.0, 53.0, 55.0),
    "frederick_chatham": (-135.5, -132.5, 56.5, 58.5),
}


def csf(sc, theta_s, theta_b):
    """CROCO set_scoord.F, NEW_S_COORD stretching function."""
    c = (1 - np.cosh(theta_s * sc)) / (np.cosh(theta_s) - 1) if theta_s > 0 else -(sc**2)
    return (np.exp(theta_b * c) - 1) / (1 - np.exp(-theta_b)) if theta_b > 0 else c


def z_w(h, sig):
    """Depths of w-levels (N+1, ny, nx) at rest."""
    n = sig["N"]
    sc = (np.arange(n + 1) - n) / n
    cs = csf(sc, sig["theta_s"], sig["theta_b"])
    hc = sig["hc"]
    return h * (hc * sc[:, None, None] + h * cs[:, None, None]) / (hc + h)


def pair_max(field_fn, mask):
    """Max of field_fn(a, b) over x- and y-neighbour pairs, put on both cells."""
    out = np.zeros(mask.shape)
    for ax in (0, 1):
        a = [slice(None)] * 2
        b = [slice(None)] * 2
        a[ax], b[ax] = slice(0, -1), slice(1, None)
        val = np.where(mask[tuple(a)] & mask[tuple(b)], field_fn(tuple(a), tuple(b)), 0.0)
        out[tuple(a)] = np.maximum(out[tuple(a)], val)
        out[tuple(b)] = np.maximum(out[tuple(b)], val)
    return out


def rx0(h, wet):
    ok = wet & (h > 0)
    return pair_max(lambda a, b: np.abs(h[a] - h[b]) / (h[a] + h[b]), ok)


def rx1(h, wet, sig):
    ok = wet & (h > 1.0)
    z = z_w(np.where(ok, h, 1.0), sig)

    def haney(a, b):
        za, zb = z[(slice(None), *a)], z[(slice(None), *b)]
        num = np.abs(za[1:] - zb[1:] + za[:-1] - zb[:-1])
        den = np.abs(za[1:] + zb[1:] - za[:-1] - zb[:-1])
        return (num / den).max(axis=0)

    return pair_max(haney, ok)


def panel(ax, lon, lat, field, title, **kw):
    im = ax.pcolormesh(lon, lat, field, shading="auto", **kw)
    plt.colorbar(im, ax=ax)
    ax.set_title(title)
    ax.set_aspect(1 / np.cos(np.deg2rad(lat.mean())))


def main() -> None:
    os.chdir(HERE)
    sig = load_ini("grid.ini")["Sigma_Params"]
    with netCDF4.Dataset("croco_grd.nc") as nc:
        lon, lat = nc["lon_rho"][:], nc["lat_rho"][:]
        h, hraw, mask = nc["h"][:], nc["hraw"][:], nc["mask_rho"][:]
    wet = mask > 0.5
    r0, r1 = rx0(h, wet), rx1(h, wet, sig)
    removed = np.where(wet, hraw - h, np.nan)
    wm = lambda f: np.ma.masked_where(~wet, f)

    fig, axs = plt.subplots(2, 3, figsize=(20, 12))
    panel(axs[0, 0], lon, lat, wm(np.log10(np.maximum(h, 1))), "log10(h), h in m (wet)")
    panel(axs[0, 1], lon, lat, mask, "mask_rho (1 = water)", cmap="Greys_r")
    panel(axs[0, 2], lon, lat, wm(r0), "rx0 (final h)", vmin=0, vmax=0.25, cmap="magma")
    panel(axs[1, 0], lon, lat, wm(r1), "rx1 (Haney), 40 levels", vmin=0, vmax=10, cmap="magma")
    panel(
        axs[1, 1],
        lon,
        lat,
        wm(removed),
        "hraw - h (m): smoothing",
        cmap="RdBu_r",
        vmin=-300,
        vmax=300,
    )
    panel(
        axs[1, 2],
        lon,
        lat,
        wm(np.minimum(h, 20)),
        "h, clipped at 20 m (flats < 0)",
        vmin=-5,
        vmax=20,
    )
    fig.tight_layout()
    fig.savefig("grid_overview.png", dpi=110)
    plt.close(fig)

    for name, (w, e, s, n) in ZOOMS.items():
        cols = (lon[0] >= w) & (lon[0] <= e)
        rows = (lat[:, 0] >= s) & (lat[:, 0] <= n)
        sub = np.ix_(rows, cols)
        fig, axs = plt.subplots(1, 2, figsize=(14, 5.5))
        panel(
            axs[0],
            lon[sub],
            lat[sub],
            np.ma.masked_where(~wet[sub], h[sub]),
            f"h (m), {name}",
            vmin=-5,
            vmax=60,
            cmap="viridis",
        )
        panel(
            axs[1],
            lon[sub],
            lat[sub],
            np.ma.masked_where(~wet[sub], hraw[sub]),
            f"hraw (m) before smoothing",
            vmin=-5,
            vmax=60,
            cmap="viridis",
        )
        fig.tight_layout()
        fig.savefig(f"grid_{name}.png", dpi=110)
        plt.close(fig)

    pm, pn = nc_metric("pm"), nc_metric("pn")
    q0 = np.percentile(r0[wet & (h > 0)], [50, 99, 100])
    q1 = np.percentile(r1[wet & (h > 1)], [50, 99, 100])
    rm1, rm99 = np.nanpercentile(removed, [1, 99])
    lines = [
        (
            f"rho points (incl. ghosts) {h.shape[1]} x {h.shape[0]}; wet {wet.sum()} "
            f"({100 * wet.mean():.0f} %)"
        ),
        (
            f"dx {1e-3 / pm.max():.2f}-{1e-3 / pm.min():.2f} km, "
            f"dy {1e-3 / pn.max():.2f}-{1e-3 / pn.min():.2f} km"
        ),
        (
            f"h on water: min {h[wet].min():.2f} m, max {h[wet].max():.1f} m; "
            f"wet cells with h < 0: {(wet & (h < 0)).sum()}, with h < 5 m: {(wet & (h < 5)).sum()}"
        ),
        f"rx0 (final h, both h > 0) median/p99/max: {q0[0]:.3f} / {q0[1]:.3f} / {q0[2]:.3f}",
        f"rx1 (h > 1 m) median/p99/max: {q1[0]:.2f} / {q1[1]:.2f} / {q1[2]:.2f}",
        (
            f"hraw - h on water: median {np.nanmedian(removed):.2f} m, 1-99% {rm1:.1f} to "
            f"{rm99:.1f} m, max |.| {np.nanmax(np.abs(removed)):.1f} m"
        ),
    ]
    (HERE / "grid_report.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def nc_metric(name):
    with netCDF4.Dataset(HERE / "croco_grd.nc") as nc:
        return nc[name][1:-1, 1:-1]


if __name__ == "__main__":
    main()
