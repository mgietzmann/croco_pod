"""Do the rivers make a fresh coastal wedge, and does it drive a coastal current?

Three cross-shore lines running south from the coast (model columns): off the Copper delta (145.5W),
the Seward line (149.47W), the outer Kenai coast (151.5W). On each, from daily averages:
- salinity and east velocity (u: + east; the coastal current runs west) against distance from the
  coast and depth;
- the thermal-wind check: the vertical shear the density field implies,
  du/dz = (g / (rho0 f)) drho/dy, integrated from 50 m up to the surface (columns >= 50 m deep), next
  to the model's own u(surface) - u(50 m). Density: UNESCO 1981 equation of state at the surface
  (no pressure term; fine for horizontal gradients in the top 50 m).
Cases: 03a (no rivers) and 04a over days 1-10 (the days 03a has); 04a and GLORYS over days 21-30.
With --vs-glorys: the run and GLORYS side by side over days 1-10 and days 21-30 instead
(coastal_current_glorys.png/.txt). GLORYS (1/12 deg) has land where the model's coastal cells are.

Usage: python coastal_current.py RUN_DIR BASE_DIR SOURCES_DIR [--vs-glorys]
Writes coastal_current.png and coastal_current.txt (or *_glorys.*) into RUN_DIR.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

LINES = {  # name: (column i, coastal row j: the water cell with land directly north)
    "Copper delta 145.5W": (153, 181),
    "Seward line 149.47W": (95, 171),
    "outer Kenai 151.5W": (66, 146),
}
GLORYS = (Path(__file__).resolve().parents[3]
          / "data/ocean/gulf_of_alaska/raw/glorys/glorys12_daily_2022-07-31_2022-09-01.nc")  # fmt: skip
G, RHO0 = 9.81, 1025.0
ZREF = -50.0
ZGRID = np.arange(-150.0, 0.1, 2.0)
KM_MAX = 120.0


def clean(a):
    a = np.asarray(a, float)
    a[np.abs(a) > 900] = np.nan
    return a


def rho_unesco(t, s):
    rw = (999.842594 + 6.793952e-2 * t - 9.095290e-3 * t**2 + 1.001685e-4 * t**3
          - 1.120083e-6 * t**4 + 6.536332e-9 * t**5)  # fmt: skip
    a = 8.24493e-1 - 4.0899e-3 * t + 7.6438e-5 * t**2 - 8.2467e-7 * t**3 + 5.3875e-9 * t**4
    b = -5.72466e-3 + 1.0227e-4 * t - 1.6546e-6 * t**2
    return rw + a * s + b * np.abs(s) ** 1.5 + 4.8314e-4 * s**2


def model_section(avg, days, i, js, h):
    """Mean over `days` of T, S, u (at rho) on the ZGRID levels for column i, rows js."""
    hc, cs = float(avg.hc), avg.Cs_rho.values
    n = len(cs)
    sr = (np.arange(n) - n + 0.5) / n
    out = {"t": [], "s": [], "u": []}
    for k in days:
        zeta = clean(avg.zeta[k, js, i])
        hh = h[js, i]
        z = np.array([zeta + (zeta + hh) * (hc * a + hh * c) / (hc + hh) for a, c in zip(sr, cs)])
        t = clean(avg.temp[k, :, js, i])
        s = clean(avg.salt[k, :, js, i])
        u = 0.5 * (clean(avg.u[k, :, js, i - 1]) + clean(avg.u[k, :, js, i]))
        for key, f in (("t", t), ("s", s), ("u", u)):
            col = np.full((len(ZGRID), len(js)), np.nan)
            for c in range(len(js)):
                ok = np.isfinite(f[:, c]) & np.isfinite(z[:, c])
                if ok.sum() > 2:
                    inside = (ZGRID >= z[ok, c].min()) & (ZGRID <= z[ok, c].max())
                    col[inside, c] = np.interp(ZGRID[inside], z[ok, c], f[ok, c])
                    top = ZGRID > z[ok, c].max()  # top half-cell: surface value
                    col[top, c] = f[ok, c][np.argmax(z[ok, c])]
            out[key].append(col)
    return {k: np.nanmean(v, axis=0) for k, v in out.items()}


def glorys_section(dates, lon0, lats):
    ds = xr.open_dataset(GLORYS)
    sel = ds.sel(longitude=lon0, method="nearest").sel(depth=slice(0, 160))
    sel = sel.sel(time=[np.datetime64(d) for d in dates])
    out = {}
    for key, var in (("t", "thetao"), ("s", "so"), ("u", "uo")):
        a = sel[var].mean("time")  # (depth, lat)
        prof = a.interp(latitude=lats).values  # (depth, n)
        z = -sel.depth.values
        col = np.full((len(ZGRID), len(lats)), np.nan)
        for c in range(len(lats)):
            ok = np.isfinite(prof[:, c])
            if ok.sum() > 1:
                zz, ff = z[ok][::-1], prof[ok, c][::-1]
                inside = (ZGRID >= zz.min()) & (ZGRID <= zz.max())
                col[inside, c] = np.interp(ZGRID[inside], zz, ff)
                col[ZGRID > zz.max(), c] = ff[-1]
        out[key] = col
    return out


def thermal_wind(sec, lat, km):
    """Surface-minus-ZREF u: from the density gradient, and the model's own [m/s], per column."""
    rho = rho_unesco(sec["t"], sec["s"])
    f = 2 * 7.2921e-5 * np.sin(np.deg2rad(lat))
    y = -km * 1e3  # north = towards the coast = larger y
    drdy = np.gradient(rho, y, axis=1)
    k0 = int(np.argmin(np.abs(ZGRID - ZREF)))
    dz = ZGRID[1] - ZGRID[0]
    tw = (G / (RHO0 * f)) * np.nansum(drdy[k0:], axis=0) * dz
    deep_enough = np.isfinite(sec["u"][k0])
    model = sec["u"][-1] - sec["u"][k0]
    return np.where(deep_enough, tw, np.nan), np.where(deep_enough, model, np.nan)


def main() -> None:
    run, base, src = (Path(a) for a in sys.argv[1:4])
    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    lon, lat, h = grd.lon_rho.values, grd.lat_rho.values, grd.h.values
    mask = grd.mask_rho.values > 0.5
    a4 = xr.open_dataset(run / "croco_avg.nc", decode_times=False)
    a3 = xr.open_dataset(base / "croco_avg.nc", decode_times=False)
    n4 = a4.sizes["time"]
    vs_glorys = "--vs-glorys" in sys.argv[4:]
    early, late = list(range(10)), list(range(20, min(30, n4)))

    def dates_of(days):
        return [(np.datetime64("1900-01-01") + np.timedelta64(int(float(a4.scrum_time[k])), "s")).astype("datetime64[D]")
                for k in days]  # fmt: skip

    legend = ("per line: surface S at the coast / 30 km / 60 km / 100 km; westward u at the surface, mean over "
              "0-30 km [m/s]; westward transport 0-60 km [Sv]; thermal wind (surface - 50 m) predicted vs model, "
              "mean over the columns >= 50 m deep within 60 km")  # fmt: skip
    lp = f"d{late[0] + 1}-{late[-1] + 1}"
    if vs_glorys:
        lines = [f"coastal current, {run} vs GLORYS: days 1-10 and {lp}", legend]
        cases = ("04a d1-10", "GLORYS d1-10", f"04a {lp}", f"GLORYS {lp}")
    else:
        lines = [f"coastal current, {run}: 03a vs 04a days 1-10; 04a vs GLORYS days {lp}", legend]
        cases = ("03a d1-10", "04a d1-10", f"04a {lp}", f"GLORYS {lp}")
    fig, axs = plt.subplots(len(LINES), len(cases), figsize=(22, 4.6 * len(LINES)), constrained_layout=True)
    for row, (name, (i, jc)) in enumerate(LINES.items()):
        js = [jc]
        while mask[js[-1] - 1, i] and (lat[jc, i] - lat[js[-1] - 1, i]) * 111.2 <= KM_MAX:
            js.append(js[-1] - 1)
        js = np.array(js)
        km = (lat[jc, i] - lat[js, i]) * 111.2
        lon0, lats = float(lon[jc, i]), lat[js, i]
        g_late = glorys_section(dates_of(late), lon0, lats)
        if vs_glorys:
            parts = (model_section(a4, early, i, js, h), glorys_section(dates_of(early), lon0, lats),
                     model_section(a4, late, i, js, h), g_late)  # fmt: skip
        else:
            parts = (model_section(a3, early, i, js, h), model_section(a4, early, i, js, h),
                     model_section(a4, late, i, js, h), g_late)  # fmt: skip
        secs = dict(zip(cases, parts))
        lines.append(f"{name} (coast {lat[jc, i]:.2f}N, {len(js)} cells to {km.max():.0f} km):")
        dzc = ZGRID[1] - ZGRID[0]
        dy = 1.0 / grd.pn.values[js, i]
        for col, (case, sec) in enumerate(secs.items()):
            s0 = sec["s"][-1]
            at = [s0[np.argmin(np.abs(km - d))] for d in (0, 30, 60, 100)]
            near30 = km <= 30
            near60 = km <= 60
            west = -np.nanmean(sec["u"][-1][near30])
            transport = -np.nansum(sec["u"][:, near60] * dzc * dy[near60]) / 1e6
            tw, mod = thermal_wind(sec, lat[jc, i], km)
            lines.append(f"   {case:12s}: S {at[0]:5.2f} / {at[1]:5.2f} / {at[2]:5.2f} / {at[3]:5.2f};  westward surface "
                         f"{west:+5.2f};  transport {transport:+5.2f};  thermal wind (westward) predicted "
                         f"{-np.nanmean(tw[near60]):+5.2f} vs model {-np.nanmean(mod[near60]):+5.2f}")  # fmt: skip
            ax = axs[row, col]
            pc = ax.pcolormesh(km, ZGRID, sec["s"], shading="nearest", cmap="viridis", vmin=26, vmax=32.5)
            cs = ax.contour(km, ZGRID, -sec["u"], levels=[-0.2, -0.1, 0.1, 0.2, 0.3, 0.4], colors="w", linewidths=0.8)
            ax.clabel(cs, fontsize=7, fmt="%.1f")
            ax.set_xlim(0, KM_MAX)
            ax.set_ylim(-150, 0)
            ax.set_title(f"{name}: {case}\nS (colour), westward u m/s (white)", fontsize=9)
            ax.set_xlabel("km from the coast")
            fig.colorbar(pc, ax=ax, shrink=0.8)
    stem = "coastal_current_glorys" if vs_glorys else "coastal_current"
    fig.savefig(run / f"{stem}.png", dpi=75)
    (run / f"{stem}.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
