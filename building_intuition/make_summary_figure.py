#!/usr/bin/env python
"""Profiles of w at the bottom wavenumber K, averaged over 1200-1800 s, for Q2 (left) and Q3 (right).

Usage: python make_summary_figure.py  (writes summary_q1_q3.png)
Same projection as compare.py. Solid = measured; in the left panel the dashed lines are linear theory for the two
sims that decay (amplitude U K h0 at the mean floor). In the right panel w is divided by U K h0.
"""
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np

DX, WL, DEPTH = 10.0, 160.0, 280.0
K = 2 * np.pi / WL
INK, INK2 = "#0b0b0b", "#52514e"
RAMP = ["#0d366b", "#1f5fb0", "#2a78d6", "#5a9be6", "#86b6ef"]
plt.rcParams.update({"figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "axes.edgecolor": INK2,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "font.size": 10,
                     "text.color": INK})


def profile(s):
    src = open(f"{s}/make_inputs.py").read()
    U, NF, H0 = (float(re.search(rf"^{k} = ([0-9.]+)", src, re.M).group(1)) for k in ("U", "NFREQ", "H0"))
    nc = netCDF4.Dataset(f"{s}/khinst_his.nc")
    t = np.asarray(nc["scrum_time"][:])
    h = np.asarray(nc["h"][1, :])
    x = (np.arange(h.size) - 0.5) * DX
    nw = nc["w"].shape[1]
    s_w = (np.arange(nw) - (nw - 1)) / (nw - 1)
    cols = np.where(np.abs(x - 0.5 * (x[0] + x[-1])) < 2 * WL)[0]
    z_ = np.arange(H0 + 2.0, 270.0, 2.0)
    a = []
    for it in np.where((t >= 1199) & (t <= 1801))[0][::2]:
        zeta = np.asarray(nc["zeta"][it, 1, cols])
        w = np.asarray(nc["w"][it, :, 1, cols])
        z = zeta + (zeta + h[cols]) * s_w[:, None]
        W = np.array([np.interp(z_ - DEPTH, z[:, j], w[:, j]) for j in range(cols.size)]).T
        a.append(np.abs(2.0 / cols.size * (W * np.exp(-1j * K * x[cols])).sum(1)))
    return U, NF, H0, z_, np.mean(a, 0)


fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 5), layout="constrained", sharey=True)
ref = "q01_single_k/sim_a_reference"
for col, s in zip(RAMP, [ref, "q02_vary_n/sim_a_n014", "q02_vary_n/sim_b_n0112", "q02_vary_n/sim_c_n008",
                         "q02_vary_n/sim_d_n004"]):
    U, NF, H0, z, w = profile(s)
    a1.plot(w, z, color=col, lw=2, label=f"{NF:g}   ({U * K / NF:.2f})")
    r2 = K**2 - (NF / U)**2
    if r2 > 0:
        a1.plot(U * K * H0 * np.exp(-np.sqrt(r2) * z), z, color=col, lw=1.2, ls="--")
a1.legend(frameon=False, title="N (1/s)   (U K / N)", loc="upper left", bbox_to_anchor=(0.55, 1.0))
a1.set(xlabel="|w| at K (m/s)", ylabel="height above mean floor (m)", title="Q2: N changes", xlim=(0, None))
for col, s in zip(RAMP[::-1], ["q03_vary_height/sim_a_h1p25", ref, "q03_vary_height/sim_b_h5",
                               "q03_vary_height/sim_c_h10", "q03_vary_height/sim_d_h20"]):
    U, NF, H0, z, w = profile(s)
    a2.plot(w / (U * K * H0), z, color=col, lw=2, label=f"{H0:g}   ({NF * H0 / U:.1f})")
a2.axvline(1.0, color=INK2, lw=0.8, ls=":")
a2.legend(frameon=False, title="h0 (m)   (N h0 / U)")
a2.set(xlabel="|w| at K / (U K h0)", title="Q3: h0 changes", xlim=(0, None))
for ax in (a1, a2):
    ax.spines[["top", "right"]].set_visible(False)
fig.savefig("summary_q1_q3.png", dpi=140)
