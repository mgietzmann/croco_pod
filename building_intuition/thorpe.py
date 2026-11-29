#!/usr/bin/env python
"""Thorpe-scale estimate of the mixing the overturns in one sim would cause in the real ocean.

Usage (from building_intuition/): python thorpe.py SIM_FOLDER --times 3600 4800 6000 [--xlim 1300 2800]

Method (as used on field profiles; Thorpe 1977, Dillon 1982, Osborn 1980):
  - In every model column between --xlim, at every record within +-150 s of each time, sort density so it is stable
    (heaviest at the bottom). The distance each cell moves is its Thorpe displacement. CROCO's levels are evenly spaced
    in each column here (Vtransform 2, hc huge), so sorting cells is sorting equal volumes.
  - An overturn is a run of cells whose displacements add up to zero only at its ends. Overturns whose density range is
    under 1e-4 kg/m3 (the inversion threshold used elsewhere) are ignored. L_T = rms displacement in the overturn.
  - N in the overturn from the sorted profile across it. Dissipation eps = 0.64 L_T^2 N^3 (W/kg), diffusivity
    K = 0.2 eps / N^2 (m2/s), given to every cell of the overturn; 0 outside overturns.
  - Averages over x are over all cells in the band (zeros included), binned by height above the mean floor (4 m bins).
Theory check (linear, f = 0): the upward energy flux of the lee wave at the floor is 0.5 rho0 m k U^3 h0^2 (W/m2) and
falls in proportion to U(z) (the momentum flux is constant until the wave breaks). The column integral rho0 * int eps dz
should not exceed it. Writes SIM/thorpe.json and SIM/thorpe.png.
"""
import argparse
import json
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

G, RHO0, DEPTH, WL = 9.81, 1000.0, 280.0, 160.0
K = 2 * np.pi / WL
p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument("sim")
p.add_argument("--times", nargs="+", type=float, required=True)
p.add_argument("--xlim", nargs=2, type=float, default=(1300.0, 2800.0))
a = p.parse_args()

src = open(f"{a.sim}/make_inputs.py").read()


def par(name):
    m = re.search(rf"^{name} = ([0-9.eE+-]+)", src, re.M)
    return float(m.group(1)) if m else None


U0, N0, H0, ZC = par("U"), par("NFREQ"), par("H0"), par("ZC")
m0 = np.sqrt(N0**2 / U0**2 - K**2)
flux0 = 0.5 * RHO0 * m0 * K * U0**3 * H0**2

nc = netCDF4.Dataset(f"{a.sim}/khinst_his.nc")
t = np.asarray(nc["scrum_time"][:])
h = np.asarray(nc["h"][1, :])
x = (np.arange(h.size) - 0.5) * 10.0
cols = np.where((x > a.xlim[0]) & (x < a.xlim[1]))[0]
nr = nc["temp"].shape[1]
s_r = (np.arange(nr) + 0.5) / nr - 1.0
zbins = np.arange(0.0, 284.0, 4.0)
zc = 0.5 * (zbins[1:] + zbins[:-1])


def overturns(rho, z):
    """rho, z from bottom (index 0) to top. Returns list of (i0, i1, L_T, N2)."""
    order = np.argsort(-rho, kind="stable")           # sorted position j holds original cell order[j]
    rs = rho[order]
    disp = np.empty(rho.size)
    disp[order] = z - z[order]                         # cell order[j] moves to height z[j]
    d = np.argsort(order) - np.arange(rho.size)       # index shift of each cell; partial sums are >= 0
    c = np.cumsum(d)                                   # and return to 0 exactly at the end of each overturn
    out, i = [], 0
    while i < rho.size:
        if d[i] == 0:
            i += 1
            continue
        j = i
        while c[j] != 0:
            j += 1
        if j > i and rho[i:j + 1].max() - rho[i:j + 1].min() > 1e-4:
            lt = np.sqrt(np.mean(disp[i:j + 1]**2))
            n2 = G / RHO0 * (rs[i] - rs[j]) / (z[j] - z[i])
            if n2 > 0:
                out.append((i, j, lt, n2))
        i = j + 1
    return out


res = {}
for T in a.times:
    idx = np.where(np.abs(t - T) <= 150.0)[0]
    eps_sum = np.zeros(zc.size)
    k_sum = np.zeros(zc.size)
    cnt = np.zeros(zc.size)
    patches = []
    col_int = []
    for it in idx:
        zeta = np.asarray(nc["zeta"][it, 1, :])
        R = np.asarray(nc["temp"][it, :, 1, :])
        for c_ in cols:
            z = zeta[c_] + (zeta[c_] + h[c_]) * s_r
            zab = z + DEPTH
            eps = np.zeros(nr)
            kk = np.zeros(nr)
            for i0, i1, lt, n2 in overturns(R[:, c_], z):
                e = 0.64 * lt**2 * n2**1.5
                eps[i0:i1 + 1] = e
                kk[i0:i1 + 1] = 0.2 * e / n2
                patches.append(dict(x=float(x[c_]), z=float(zab[(i0 + i1) // 2]), thick=float(z[i1] - z[i0]),
                                    LT=float(lt), N=float(np.sqrt(n2)), eps=float(e), K=float(0.2 * e / n2)))
            dz = (zeta[c_] + h[c_]) / nr
            col_int.append(RHO0 * eps.sum() * dz)
            b = np.digitize(zab, zbins) - 1
            ok = (b >= 0) & (b < zc.size)
            np.add.at(eps_sum, b[ok], eps[ok])
            np.add.at(k_sum, b[ok], kk[ok])
            np.add.at(cnt, b[ok], 1)
    eps_prof = eps_sum / np.maximum(cnt, 1)
    k_prof = k_sum / np.maximum(cnt, 1)
    lt = np.array([q["LT"] for q in patches]) if patches else np.array([np.nan])
    res[T] = dict(records=int(idx.size), overturns_per_record=len(patches) / max(idx.size, 1),
                  LT_median=float(np.nanmedian(lt)), LT_max=float(np.nanmax(lt)),
                  height_range=[float(min(q["z"] for q in patches)), float(max(q["z"] for q in patches))]
                  if patches else None,
                  eps_in_overturns_median=float(np.median([q["eps"] for q in patches])) if patches else None,
                  K_in_overturns_median=float(np.median([q["K"] for q in patches])) if patches else None,
                  eps_band_max=float(eps_prof.max()), eps_band_max_height=float(zc[np.argmax(eps_prof)]),
                  K_band_max=float(k_prof.max()),
                  column_dissipation_W_m2=float(np.mean(col_int)),
                  eps_profile=eps_prof.tolist(), K_profile=k_prof.tolist(), patches=patches[:2000])

zb = 95.0 if ZC else 0.0
flux_b = flux0 * (1 - zb / ZC) if ZC else flux0
out = dict(theory=dict(energy_flux_floor_W_m2=flux0, energy_flux_at_95m_W_m2=flux_b if ZC else None),
           z=zc.tolist(), results={str(int(k)): v for k, v in res.items()})
json.dump(out, open(f"{a.sim}/thorpe.json", "w"), indent=1)

print(f"{a.sim}: theory energy flux from the bumps {flux0:.3f} W/m2" +
      (f", {flux_b:.3f} W/m2 left at 95 m (U falls)" if ZC else ""))
for T, r in res.items():
    if not r["height_range"]:
        print(f"  t={T:5.0f}: no overturns")
        continue
    print(f"  t={T:5.0f}: {r['overturns_per_record']:.0f} overturns per record at {r['height_range'][0]:.0f}-"
          f"{r['height_range'][1]:.0f} m; L_T median {r['LT_median']:.2f} m, max {r['LT_max']:.2f} m; inside overturns "
          f"eps median {r['eps_in_overturns_median']:.1e} W/kg, K median {r['K_in_overturns_median']:.1e} m2/s; "
          f"band-averaged eps max {r['eps_band_max']:.1e} at {r['eps_band_max_height']:.0f} m, K max {r['K_band_max']:.1e}; "
          f"column total rho0*int(eps) {r['column_dissipation_W_m2']:.4f} W/m2")

ink2 = "#52514e"
plt.rcParams.update({"figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "axes.edgecolor": ink2,
                     "axes.labelcolor": ink2, "xtick.color": ink2, "ytick.color": ink2, "font.size": 9})
ramp = ["#9ecae1", "#4292c6", "#2a78d6", "#174a8c", "#08254a"]
fig, ax = plt.subplots(1, 3, figsize=(13, 4.6), layout="constrained", gridspec_kw=dict(width_ratios=[1, 1, 1.6]))
for c, (T, r) in zip(ramp[-len(res):], res.items()):
    e = np.array(r["eps_profile"])
    kk = np.array(r["K_profile"])
    ax[0].semilogx(np.where(e > 0, e, np.nan), zc, color=c, lw=1.6, label=f"{T:.0f} s")
    ax[1].semilogx(np.where(kk > 0, kk, np.nan), zc, color=c, lw=1.6)
for v, lab in ((1.4e-7, "molecular (heat)"), (1e-5, "typical open ocean")):
    ax[1].axvline(v, color=ink2, lw=0.8, ls=":")
    ax[1].text(v * 1.15, 270, lab, rotation=90, va="top", fontsize=7.5, color=ink2)
ax[0].set(xlabel="eps averaged over x (W/kg)", ylabel="height above mean floor (m)", ylim=(0, 280))
ax[1].set(xlabel="K averaged over x (m²/s)", ylim=(0, 280))
ax[0].legend(frameon=False, fontsize=8)
Tl = list(res)[-1]
P = res[Tl]["patches"]
if P:
    sc = ax[2].scatter([q["x"] for q in P], [q["z"] for q in P], s=[4 + 6 * q["LT"] for q in P],
                       c=np.log10([q["eps"] for q in P]), cmap="viridis", alpha=0.6, lw=0)
    fig.colorbar(sc, ax=ax[2], label="log10 eps in the overturn (W/kg)")
ax[2].fill_between(x, DEPTH - h, -5, color="#8a8780", lw=0)
ax[2].set(xlim=a.xlim, ylim=(-5, 280), xlabel="x (m)", title=f"overturns at {Tl:.0f} s +-150 s (size ~ L_T)")
for a_ in ax:
    a_.spines[["top", "right"]].set_visible(False)
fig.suptitle(f"{a.sim}: Thorpe-scale estimate", x=0.01, ha="left")
fig.savefig(f"{a.sim}/thorpe.png", dpi=130)
