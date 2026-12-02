"""Area-averaged T(z), S(z) profile from GLORYS12 for 00b (horizontally uniform start).

Averages potential temperature (thetao) and salinity (so) over the GLORYS water points of the model
box (156-144W, 54.0-61.7N) at each GLORYS level, weighted by cos(lat). Two versions for comparison:
all water, and only columns deeper than 1000 m.

Usage: python make_profile.py [YYYY-MM]  -> profile_<YYYY-MM>.csv, profile_<YYYY-MM>.png
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[3] / "data" / "ocean" / "gulf_of_alaska" / "raw" / "glorys"
BOX = {"west": -156.0, "east": -144.0, "south": 54.0, "north": 61.7}
DEEP = 1000.0  # m: "deep columns" have water below this


def area_mean(field, weights, select):
    w = np.where(select & np.isfinite(field), weights, 0.0)
    total = w.sum(axis=(1, 2))
    mean = np.nansum(np.nan_to_num(field) * w, axis=(1, 2)) / np.where(total > 0, total, np.nan)
    return mean, total


def sigma_theta(t, s):
    """Potential density anomaly at the surface (kg/m3), UNESCO 1981 at p = 0 (simplified)."""
    rho_w = (
        999.842594
        + 6.793952e-2 * t
        - 9.095290e-3 * t**2
        + 1.001685e-4 * t**3
        - 1.120083e-6 * t**4
        + 6.536332e-9 * t**5
    )
    a = 8.24493e-1 - 4.0899e-3 * t + 7.6438e-5 * t**2 - 8.2467e-7 * t**3 + 5.3875e-9 * t**4
    b = -5.72466e-3 + 1.0227e-4 * t - 1.6546e-6 * t**2
    return rho_w + a * s + b * s**1.5 + 4.8314e-4 * s**2 - 1000.0


def main() -> None:
    month = sys.argv[1] if len(sys.argv) > 1 else "2022-08"
    ds = xr.open_dataset(RAW / f"glorys12_monthly_{month}.nc").isel(time=0)
    ds = ds.sel(
        longitude=slice(BOX["west"], BOX["east"]), latitude=slice(BOX["south"], BOX["north"])
    )
    t, s, z = ds.thetao.values, ds.so.values, ds.depth.values
    lat = ds.latitude.values
    weights = np.broadcast_to(np.cos(np.deg2rad(lat))[None, :, None], t.shape)
    wet = np.isfinite(t)
    deep_cols = wet & (np.isfinite(t[np.searchsorted(z, DEEP)])[None])
    rows = {}
    for name, sel in (("all", wet), ("deep", deep_cols)):
        rows[f"t_{name}"], _ = area_mean(t, weights, sel)
        rows[f"s_{name}"], _ = area_mean(s, weights, sel)
    count = wet.sum(axis=(1, 2))

    out = HERE / f"profile_{month}.csv"
    with out.open("w") as f:
        f.write("depth_m,temp_all,salt_all,temp_deep,salt_deep,n_points_all\n")
        for k in range(len(z)):
            f.write(
                f"{z[k]:.3f},{rows['t_all'][k]:.4f},{rows['s_all'][k]:.4f},"
                f"{rows['t_deep'][k]:.4f},{rows['s_deep'][k]:.4f},{count[k]}\n"
            )
    print(f"wrote {out}")
    for k in [0, 10, 18, 22, 25, 30, 34, 40, 45, 49]:
        print(
            f"  {z[k]:7.1f} m: all T {rows['t_all'][k]:6.2f} S {rows['s_all'][k]:6.3f} | "
            f"deep T {rows['t_deep'][k]:6.2f} S {rows['s_deep'][k]:6.3f} | points {count[k]}"
        )

    fig, axs = plt.subplots(1, 3, figsize=(14, 6), sharey=True)
    for name, style in (("all", "-"), ("deep", "--")):
        tt, ss = rows[f"t_{name}"], rows[f"s_{name}"]
        label = "all water" if name == "all" else f"columns deeper than {DEEP:.0f} m"
        axs[0].plot(tt, z, style, label=label)
        axs[1].plot(ss, z, style, label=label)
        axs[2].plot(sigma_theta(tt, ss), z, style, label=label)
    for ax, xl in zip(axs, ["potential temperature (°C)", "salinity", "sigma-theta (kg/m³)"]):
        ax.set_xlabel(xl)
        ax.set_yscale("symlog", linthresh=100)
        ax.grid(alpha=0.3)
    axs[0].invert_yaxis()
    axs[0].set_ylabel("depth (m), linear to 100 m then log")
    axs[0].legend()
    fig.suptitle(f"GLORYS12 {month} monthly mean, area average over the model box")
    fig.tight_layout()
    fig.savefig(HERE / f"profile_{month}.png", dpi=120)
    print(f"wrote {HERE / f'profile_{month}.png'}")


if __name__ == "__main__":
    main()
