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
LLM, MMM, N = 32, 1, 256
DX = 20.0         # m
DEPTH = 512.0     # m, flat bottom
KH_DEPTH = 256.0  # m, depth of the stock case; sets the profiles below
F = 0.0           # Coriolis parameter, 1/s

# Vertical coordinate (must match S-coord in croco.in: theta_s = theta_b = 0)
HC = 1.0e16

# Shear layer and seed
Z0 = -0.5 * KH_DEPTH   # centre, m
DU = 1.0               # m/s; layers move at -DU (top) and +DU (bottom)
HU = 40.0              # half-thickness, m
HUP = 0.15 * KH_DEPTH  # vertical scale of the seed, m
SEED = 0.01            # amplitude, fraction of DU
NWAVES = 1             # waves across the box


def density(z):
    """Tracer "temp" of KH_INST, as in ana_initial.F (Tcoef = 1 in croco.in).

    Below KH_DEPTH the same formula carries on, so the weak linear part keeps
    cooling with depth.
    """
    drho, htemp = 0.075, 10.0
    return 13.0 + drho * (0.1 * (z - Z0) / KH_DEPTH + np.tanh((z - Z0) / htemp))


def levels(sc, cs):
    """set_depth.F with NEW_S_COORD and zeta = 0."""
    z0 = HC * sc + cs * DEPTH
    return z0 * DEPTH * (1.0 / (DEPTH + HC))


L, M = LLM + 2, MMM + 2
xl, el = LLM * DX, MMM * DX
x_rho = (np.arange(L) - 0.5) * DX           # rho points i = 0 .. LLM+1
y_rho = (np.arange(M) - 0.5) * DX
x_u = np.arange(L - 1) * DX                 # u points i = 1 .. LLM+1

sc_r = (np.arange(1, N + 1) - N - 0.5) / N
sc_w = (np.arange(0, N + 1) - N) / N
z_r = levels(sc_r, -sc_r**2)
z_w = levels(sc_w, -sc_w**2)
dz = np.diff(z_w)

base = -DU * np.tanh((z_r - Z0) / HU)
shape = -2.0 * np.tanh((z_r - Z0) / HUP) * (1.0 - np.tanh((z_r - Z0) / HUP)**2)
k2 = 2.0 * NWAVES * np.pi / xl
u = base[:, None] + SEED * DU * shape[:, None] * np.sin(k2 * x_u)[None, :]
u -= (dz[:, None] * u).sum(axis=0) / dz.sum()      # zero depth-mean flow
temp = np.repeat(density(z_r)[:, None], L, axis=1)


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
    add(nc, "h", r2d, DEPTH, "meter")
    add(nc, "f", r2d, F, "second-1")
    add(nc, "pm", r2d, 1.0 / DX, "meter-1")
    add(nc, "pn", r2d, 1.0 / DX, "meter-1")
    add(nc, "x_rho", r2d, np.broadcast_to(x_rho, (M, L)), "meter")
    add(nc, "y_rho", r2d, np.broadcast_to(y_rho[:, None], (M, L)), "meter")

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
            ("temp", ("time", "s_rho") + r, np.repeat(temp[:, None, :], M, axis=1), "Celsius")):
        var = nc.createVariable(name, "f8", dims)
        var.units = units
        shape_ = tuple(1 if d == "time" else nc.dimensions[d].size for d in dims)
        var[0] = np.broadcast_to(data, shape_[1:]) if np.ndim(data) == 0 else data

print(f"{L} x {M} x {N} points, depth {DEPTH:g} m, dz = {dz.min():.4g} m")
print(f"temp {temp.min():.4f} .. {temp.max():.4f}   u {u.min():.4f} .. {u.max():.4f}")
