#!/usr/bin/env python
"""Write croco_grd.nc and croco_ini.nc for the KH_INST case.

Replaces CROCO's analytic setup (ANA_GRID and ANA_INITIAL off in cppdefs.h):
depth, spacing, flow and density are set here, not in Fortran. LLM, MMM and N
must match LLm0, MMm0 and N in param.h. The formulas are those of CROCO v2.1.3
ana_grid.F and ana_initial.F for KH_INST.

Not reproduced: the seed in the vertical velocity. get_initial.F reads no w,
so the run starts with w = 0 and only the u seed.

    python make_inputs.py
"""
import numpy as np
from netCDF4 import Dataset

# Grid (must match param.h)
LLM, MMM, N = 960, 1, 550
DX = 20.0         # m
DEPTH = 1100.0    # m, away from the sill
RIDGE_X = 8320.0  # m, where the higher ridge top (x = 0 in topo_fig2.csv) sits in the box
SMOOTH = 50.0     # m, running-mean window on the digitized sill, removes its 1-6 m steps
KH_DEPTH = 256.0  # m, depth of the stock case; sets the seed height below
F = 0.0           # Coriolis parameter, 1/s

# Vertical coordinate (must match S-coord in croco.in: theta_s = theta_b = 0)
HC = 1.0e16

# Shear layer and seed
Z0 = -0.5 * DEPTH      # centre, m
DU = 0.0               # m/s; layers move at -DU (top) and +DU (bottom)
HU = 40.0              # half-thickness, m
HUP = 0.15 * KH_DEPTH  # vertical scale of the seed, m
SEED = 0.01            # amplitude, fraction of DU
NWAVES = 2             # waves across the box

# Open edges (west and east): depth-uniform u, the same on both sides, K1 tide
# u = EDGE_U sin(K1_SIGMA t). The peak gives 0.55 m/s over the 274.27 m ridge top.
EDGE_U = 0.55 * 274.27 / 1100.0   # m/s
K1_SIGMA = 7.292e-5               # 1/s
BRY_DT, BRY_END = 10.0, 44400.0   # s, boundary file spacing and length


def density(z):
    """Sigma-theta carried by the tracer "temp" (lin_EOS_cff = 0 0 0 -1 0 in croco.in).

    Exponential fit to Abe & Nakamura (2013) Fig. 2, from
    sims/amchitka/prepro/strat_exp.json.
    """
    return 27.489096127855454 - 1.259645060736728 * np.exp(z / 397.4708230530535)


def levels(sc, cs, h):
    """set_depth.F with NEW_S_COORD and zeta = 0; h may be a column depth array."""
    z0 = HC * sc[:, None] + cs[:, None] * h
    return z0 * h * (1.0 / (h + HC))


L, M = LLM + 2, MMM + 2
xl, el = LLM * DX, MMM * DX
x_rho = (np.arange(L) - 0.5) * DX           # rho points i = 0 .. LLM+1
y_rho = (np.arange(M) - 0.5) * DX
x_u = np.arange(L - 1) * DX                 # u points i = 1 .. LLM+1

sc_r = (np.arange(1, N + 1) - N - 0.5) / N
sc_w = (np.arange(0, N + 1) - N) / N
# Sill: Abe & Nakamura (2013) Fig. 2, digitized by sims/amchitka/prepro/digitize_fig2.py
topo = np.genfromtxt("topo_fig2.csv", delimiter=",", names=True)
xt, zt = topo["x_km"] * 1e3, topo["z_m"]
n = int(round(SMOOTH / np.median(np.diff(xt)))) | 1
zt = np.convolve(np.pad(zt, n // 2, mode="edge"), np.ones(n) / n, mode="valid")
h = np.minimum(-np.interp(x_rho - RIDGE_X, xt, zt, left=-DEPTH, right=-DEPTH), DEPTH)
z_r = levels(sc_r, -sc_r**2, h)
h_u = 0.5 * (h[1:] + h[:-1])
z_u = levels(sc_r, -sc_r**2, h_u)
dz = np.diff(levels(sc_w, -sc_w**2, h_u), axis=0)

base = -DU * np.tanh((z_u - Z0) / HU)
shape = -2.0 * np.tanh((z_u - Z0) / HUP) * (1.0 - np.tanh((z_u - Z0) / HUP)**2)
k2 = 2.0 * NWAVES * np.pi / xl
u = base + SEED * DU * shape * np.sin(k2 * x_u)[None, :]
# Zero depth-mean flow in every column, by changing the lower layer only: where the
# bottom rises the lower layer speeds up and the upper layer is left alone. (Stock
# KH_INST subtracts the mean from the whole column; over a bump that changes the
# upper layer's transport too and shoves the interface at t = 0.)
lower = 0.5 * (1.0 - np.tanh((z_u - Z0) / HU))
u -= (dz * u).sum(axis=0) / (dz * lower).sum(axis=0) * lower
temp = density(z_r)


def add(nc, name, dims, data, units):
    v = nc.createVariable(name, "f8", dims)
    v.units = units
    v[...] = data


with Dataset("croco_grd.nc", "w") as nc:
    for name, size in (("xi_rho", L), ("eta_rho", M), ("xi_u", L - 1),
                       ("eta_v", M - 1), ("one", 1)):
        nc.createDimension(name, size)
    v = nc.createVariable("spherical", "S1", ("one",))
    v[:] = np.array(["F"], dtype="S1")
    add(nc, "xl", ("one",), xl, "meter")
    add(nc, "el", ("one",), el, "meter")
    r2d = ("eta_rho", "xi_rho")
    add(nc, "h", r2d, np.broadcast_to(h, (M, L)), "meter")
    add(nc, "f", r2d, F, "second-1")
    add(nc, "pm", r2d, 1.0 / DX, "meter-1")
    add(nc, "pn", r2d, 1.0 / DX, "meter-1")
    add(nc, "x_rho", r2d, np.broadcast_to(x_rho, (M, L)), "meter")
    add(nc, "y_rho", r2d, np.broadcast_to(y_rho[:, None], (M, L)), "meter")
    # Bottom roughness: sticky where the floor rises more than 5 m, slick elsewhere.
    # get_grid.F floors z0b at 1e-7 m after reading it.
    z0b = np.where(DEPTH - h > 5.0, 1.0e-3, 1.0e-50)
    add(nc, "z0b", r2d, np.broadcast_to(z0b, (M, L)), "meter")

with Dataset("croco_ini.nc", "w") as nc:
    for name, size in (("xi_rho", L), ("eta_rho", M), ("xi_u", L - 1),
                       ("eta_v", M - 1), ("s_rho", N), ("s_w", N + 1),
                       ("time", None)):
        nc.createDimension(name, size)
    t = nc.createVariable("scrum_time", "f8", ("time",))
    t.units = "second"
    t[0] = 0.0
    r, uu, vv = ("eta_rho", "xi_rho"), ("eta_rho", "xi_u"), ("eta_v", "xi_rho")
    for name, dims, data, units in (
            ("zeta", ("time",) + r, 0.0, "meter"),
            ("ubar", ("time",) + uu, 0.0, "meter second-1"),
            ("vbar", ("time",) + vv, 0.0, "meter second-1"),
            ("u", ("time", "s_rho") + uu, np.repeat(u[:, None, :], M, axis=1), "meter second-1"),
            ("v", ("time", "s_rho") + vv, 0.0, "meter second-1"),
            ("temp", ("time", "s_rho") + r, np.repeat(temp[:, None, :], M, axis=1), "kilogram meter-3")):
        var = nc.createVariable(name, "f8", dims)
        var.units = units
        shape_ = tuple(1 if d == "time" else nc.dimensions[d].size for d in dims)
        var[0] = np.broadcast_to(data, shape_[1:]) if np.ndim(data) == 0 else data

with Dataset("croco_bry.nc", "w") as nc:
    tb = np.arange(0.0, BRY_END + BRY_DT, BRY_DT)
    ub = EDGE_U * np.sin(K1_SIGMA * tb)
    nt = tb.size
    for name, size in (("xi_rho", L), ("xi_u", L - 1), ("eta_rho", M),
                       ("eta_v", M - 1), ("s_rho", N), ("bry_time", None)):
        nc.createDimension(name, size)
    v = nc.createVariable("bry_time", "f8", ("bry_time",))
    v.units = "day"
    v[:] = tb / 86400.0
    for side, i in (("west", 0), ("east", L - 1)):
        e = ("bry_time", "eta_rho")
        add(nc, f"zeta_{side}", e, np.zeros((nt, M)), "meter")
        add(nc, f"ubar_{side}", e, np.repeat(ub[:, None], M, axis=1), "meter second-1")
        add(nc, f"vbar_{side}", ("bry_time", "eta_v"), np.zeros((nt, M - 1)), "meter second-1")
        add(nc, f"u_{side}", ("bry_time", "s_rho", "eta_rho"),
            np.broadcast_to(ub[:, None, None], (nt, N, M)), "meter second-1")
        add(nc, f"v_{side}", ("bry_time", "s_rho", "eta_v"), np.zeros((nt, N, M - 1)), "meter second-1")
        add(nc, f"temp_{side}", ("bry_time", "s_rho", "eta_rho"),
            np.broadcast_to(temp[:, i][None, :, None], (nt, N, M)), "kilogram meter-3")

print(f"{L} x {M} x {N} points, depth {h.min():g} .. {h.max():g} m, "
      f"dz {dz.min():.4g} .. {dz.max():.4g} m")
print(f"temp {temp.min():.4f} .. {temp.max():.4f}   u {u.min():.4f} .. {u.max():.4f}")
