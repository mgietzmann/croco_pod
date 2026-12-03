"""Cook Inlet salt budget from DIAGNOSTICS_TS (04a_diag): does horizontal mixing do anything?

With TS_HADV_WENO5, CROCO's DIAGNOSTICS_TS stores only the centred (C6) part of horizontal advection
in salt_xadv, salt_yadv (step3d_t.F); the rest of WENO5 (its implicit numerical diffusion) goes into
THmix there, but t3dmix_S.F then overwrites THmix with the explicit mixing (TS_DIF2 is on, tnu2 = 0:
only the sponge at the open edges). So salt_hmix = explicit (sponge) mixing, and the numerical
diffusion = rate - (all stored terms), exact cell by cell (all terms share the volume factor).
salt_vmix is GLS vertical mixing, salt_vadv vertical advection, salt_forc surface salt flux, salt_rate
the change. All are daily averages per unit volume [PSU/s]; volume integrals here use the daily-mean
cell volume (from the daily-mean sea level), so they carry an error from the tidal covariance of
volume and term — fine for comparing terms, not exact.

1. Per box (water north of the Forelands, of mid inlet, of the lower inlet; as cook_exchange.py),
   per day: volume-integrated terms [PSU m3/s]. Inside a box, centred advection + numerical
   diffusion sum to the salt carried across the section, vertical terms to ~0.
2. Numerical diffusion as an equivalent eddy diffusivity at the Forelands: K = (salt diffused into
   the upper box) / (section area x along-inlet salinity gradient), next to what the freshwater
   budget needs (~1,800 m2/s, cook_exchange NOTES).
3. Maps, mean of days 3..last: depth-integrated |centred advection|, numerical diffusion and vertical
   mixing [PSU m/s] (salt_budget.png).

Usage: python salt_budget.py RUN_DIR SOURCES_DIR    (RUN_DIR with croco_dia_avg.nc, croco_avg.nc)
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr
from scipy import ndimage

SECTIONS = {"Forelands": (188, 63, 68), "mid inlet (Kalgin)": (173, 47, 66), "lower inlet": (155, 35, 69)}
UPPER_CELL = (200, 80)
TERMS = ("xadv", "yadv", "vadv", "hmix", "vmix", "forc", "rate")
NEEDED_K = 1800.0  # m2/s, from the freshwater budget (NOTES, cook_exchange)


def clean(a):
    a = np.asarray(a, float)
    a[np.abs(a) > 900] = np.nan
    return a


def hz(avg, zeta, h):
    hc = float(avg.hc)
    cs = avg.Cs_w.values
    n = len(cs) - 1
    s = (np.arange(n + 1) - n) / n
    zw = np.array([zeta + (zeta + h) * (hc * a + h * c) / (hc + h) for a, c in zip(s, cs)])
    return np.diff(zw, axis=0)


def main() -> None:
    run, src = Path(sys.argv[1]), Path(sys.argv[2])
    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    lon, lat, h = grd.lon_rho.values, grd.lat_rho.values, grd.h.values
    mask = grd.mask_rho.values > 0.5
    area = 1.0 / (grd.pm.values * grd.pn.values)
    dx = 1.0 / grd.pm.values
    dia = xr.open_dataset(run / "croco_dia_avg.nc", decode_times=False)
    avg = xr.open_dataset(run / "croco_avg.nc", decode_times=False)
    nd = min(dia.sizes["time"], avg.sizes["time"])
    boxes = {}
    for name, (j, _, _) in SECTIONS.items():
        north = mask.copy()
        north[: j + 1] = False
        labels, _ = ndimage.label(north)
        boxes[name] = labels == labels[UPPER_CELL]
    head = (f"Cook Inlet salt budget, {run}: {nd} daily averages; volume-integrated terms [PSU m3/s] "
            "(daily-mean volumes: approximate)")  # fmt: skip
    lines = [head]
    maps = {"adv": 0.0, "hmix": 0.0, "vmix": 0.0}
    upper_hmix = []
    for k in range(nd):
        vol = np.nan_to_num(hz(avg, clean(avg.zeta[k]), h) * area)  # (z, y, x); dry cells 0
        terms = {t: np.nan_to_num(clean(dia[f"salt_{t}"][k])) * vol for t in TERMS}
        terms["num"] = terms["rate"] - sum(terms[t] for t in TERMS if t != "rate")  # WENO5 - C6
        lines.append(f"day {k + 1}:")
        for name, box in boxes.items():
            b = box[None]
            sums = {t: float(np.where(b, terms[t], 0.0).sum()) for t in (*TERMS, "num")}
            num_abs = float(np.abs(np.where(b, terms["num"], 0.0).sum(0)).sum())
            adv_abs = float(np.abs(np.where(b, terms["xadv"] + terms["yadv"], 0.0).sum(0)).sum())
            vmix_abs = float(np.abs(np.where(b, terms["vmix"], 0.0)).sum(0).sum())
            lines.append(f"   north of {name:18s}: net: centred adv {sums['xadv'] + sums['yadv']:+10.0f}  "
                         f"num. diffusion {sums['num']:+8.0f}  explicit mix {sums['hmix']:+6.0f}  "
                         f"vert adv {sums['vadv']:+5.0f}  vert mix {sums['vmix']:+5.0f}  forcing {sums['forc']:+7.0f}  "
                         f"rate {sums['rate']:+10.0f};  |cell sums|: centred adv {adv_abs:8.0f}  "
                         f"num. diffusion {num_abs:7.0f}  vert mix {vmix_abs:7.0f}")  # fmt: skip
            if name == "Forelands":
                upper_hmix.append(sums["num"])
        if k >= 2:
            maps["adv"] = maps["adv"] + np.abs((terms["xadv"] + terms["yadv"]).sum(0)) / area
            maps["hmix"] = maps["hmix"] + (terms["num"].sum(0)) / area
            maps["vmix"] = maps["vmix"] + np.abs(terms["vmix"]).sum(0) / area
    # 2. numerical diffusion as K at the Forelands
    j, i0, i1 = SECTIONS["Forelands"]
    ii = np.arange(i0, i1 + 1)
    sec_area = np.sum(0.5 * (h[j, ii] + h[j + 1, ii]) * 0.5 * (dx[j, ii] + dx[j + 1, ii]))
    lines.append("")
    lines.append(f"2. numerical diffusion into the upper inlet as an eddy diffusivity at the Forelands "
                 f"(section {sec_area / 1e6:.2f} km2; gradient between the upper inlet (200,75:85) and Kalgin (row 173))")  # fmt: skip
    for k in range(nd):
        s = clean(avg.salt[k, -1])
        s_up = np.nanmean(s[195:200, 75:85])
        s_mid = np.nanmean(s[173, 47:67][mask[173, 47:67]])
        dist = (np.mean(lat[195:200, 80]) - lat[173, 56]) * 111.2e3
        grad = (s_mid - s_up) / dist  # PSU/m, salinity rising seaward
        kk = upper_hmix[k] / (sec_area * grad)
        lines.append(f"   day {k + 1}: diffused into the box {upper_hmix[k]:+8.0f} PSU m3/s; S upper {s_up:.1f}, "
                     f"Kalgin {s_mid:.1f} -> K_num = {kk:6.0f} m2/s  (freshwater budget needs ~{NEEDED_K:.0f})")  # fmt: skip
    # 3. maps
    nmap = max(nd - 2, 1)
    fig, axs = plt.subplots(1, 3, figsize=(18, 7), constrained_layout=True)
    for ax, (key, title, kw) in zip(axs, (
        ("adv", "|centred horizontal advection|", {"cmap": "magma_r", "vmin": 0, "vmax": 2e-3}),
        ("hmix", "numerical diffusion (WENO5 - C6), + = salt added", {"cmap": "RdBu_r", "vmin": -5e-4, "vmax": 5e-4}),
        ("vmix", "|vertical mixing|", {"cmap": "magma_r", "vmin": 0, "vmax": 2e-3}),
    )):  # fmt: skip
        field = np.where(mask, maps[key] / nmap, np.nan)
        pc = ax.pcolormesh(lon, lat, field, shading="auto", **kw)
        ax.contour(lon, lat, mask, [0.5], colors="k", linewidths=0.4)
        for name, (jj, a, b) in SECTIONS.items():
            ax.plot(lon[jj, a : b + 1], 0.5 * (lat[jj, a : b + 1] + lat[jj + 1, a : b + 1]), "c-", lw=2)
        ax.set_xlim(-154.5, -149.0)
        ax.set_ylim(58.8, 61.6)
        ax.set_aspect(1 / np.cos(np.deg2rad(60.2)))
        ax.set_title(f"{title}\ndepth-integrated, mean of days 3-{nd} [PSU m/s]")
        fig.colorbar(pc, ax=ax, shrink=0.7)
    fig.savefig(run / "salt_budget.png", dpi=80)
    (run / "salt_budget.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
