# ibc

**Status:** implemented

## Table of Contents

- [ibc](#ibc)
  - [Table of Contents](#table-of-contents)
  - [Purpose](#purpose)
  - [Scope](#scope)
  - [Background](#background)
  - [Decisions](#decisions)
  - [Design](#design)
    - [Interface](#interface)
    - [Behaviour](#behaviour)
    - [Depth-mean fix](#depth-mean-fix)
    - [Checks](#checks)
    - [Result](#result)

## Purpose

Make a configuration's initial and boundary files from an ocean reanalysis (e.g. GLORYS12) with
croco_pytools' `make_ini.py` / `make_bry.py`, and make them safe to use: catch pytools failures that exit 0,
put daily-mean boundary records at mid-day, correct pytools' depth-mean error, and check the files for
holes. Replaces the per-sim `make_inputs.py` (`sims/gulf_2km/02_currents`, `sims/gulf_2km_apr/02_currents`).

## Scope

Covers running pytools' initial and boundary scripts on an existing `ibc.ini`, and post-processing and
checking their output.

Does not cover:
- writing `ibc.ini` (dates, sigma parameters, input files): by hand, copied from an earlier sim;
- downloading the reanalysis: `data/ocean/<region>/fetch_glorys.py`;
- the grid, tides, atmosphere, rivers: `make_grid.py`, `make_tides.py`, [hrrr_ak.md](hrrr_ak.md),
  [rivers.md](rivers.md);
- what the run does with the files (`croco.in`, CPP keys): the croco skill's `guides/ocean_forcing.md`.

## Background

pytools' `uv_conserv = 1` is meant to make the depth-mean of the 3D velocity equal the reanalysis's
depth-mean (`ubar`, `vbar`). `ibc_tools.py` `get_uv` does it as

```
u = u_sigma - vintegr(u_sigma, z_w, z_r) / h + ubar_ogcm
```

The integral covers the water column h + zeta, but is divided by h. Where h ≈ 0 (drying flats on a grid
that goes below 0) the subtracted "mean" is (h + zeta)/h times too big: gulf_2km_apr had depth-uniform
u = 27.4 m/s where `ubar` = −0.18 m/s (h −0.0008 m, zeta 0.24 m, factor −295). Harmless while the cell is dry;
a step-0 blow-up once croco-rivers carved it into a channel.

## Decisions

- Chose a thin wrapper around an existing `ibc.ini` over the tool writing `ibc.ini` from dates, because the
  ini is pytools' own config and is copied and re-dated in a minute; our own config would be a second layer
  to keep in sync with pytools. (User, 2026-12-07.)
- Chose fixing pytools' output over patching `$PYTOOLS_DIR`, because edits under `/opt` are lost on
  rebuild (CLAUDE.md "Things that don't persist").
- Chose u ← u − ⟨u⟩ + ubar (keep pytools' vertical shape, set its depth-mean) over recomputing from the
  reanalysis, because it gives exactly what `uv_conserv` intends from what pytools wrote, without redoing
  its interpolation. ⟨·⟩ needs no division by depth (see [Depth-mean fix](#depth-mean-fix)), so h ≈ 0 and
  h < 0 are safe.
- Chose to apply the fix always (with `uv_conserv = 1`) over only where |u| is large, because the error is
  a factor zeta/h on every shallow cell, not only on the blown-up ones.
- Chose shifting boundary times by half the record interval only for daily input (`ibc_freq = 1D`), because
  GLORYS daily means are stamped 00:00 of their day but average the whole day (inferred: NCAR's copy gives
  the same day's 12:00). Other frequencies (instantaneous, e.g. hourly) are left as stamped.
- Chose finding the output files by name prefix and modification time over rebuilding pytools' file names,
  because the names depend on reader, dates and zoom options inside pytools (`croco_bry_mercator_.nc`).
- Chose stopping on `NEW_S_COORD` files only, because the depth shares below are that transform's; the
  old transform fails loudly instead of being half-supported.
- Chose leaving pytools' files in place when the checks fail over removing them (Code.md's "leave
  nothing behind"), because a bad initial or boundary file is what one wants to open and look at; the
  error names the problems. (User, 2026-12-07.)
- Chose marking each step in the file (attributes) and skipping a step already marked, so rerunning the
  post-processing on the same files changes nothing.

## Design

### Interface

```python
alligator.ibc.make_ibc(ini_path, *, ini=True, bry=True) -> dict[str, pathlib.Path]
```

| Argument | Meaning |
|---|---|
| `ini_path` | pytools `ibc.ini`; `croco_files_dir` in it is where the grid is and the files go |
| `ini`, `bry` | make the initial / boundary file |

Returns `{"ini": path, "bry": path}` of the files made. CLI: `croco-ibc IBC_INI [--no-ini] [--no-bry]`
(`alligator/cli/ibc.py`); prints each step's summary (below) and exits non-zero on any failure.

### Behaviour

1. Fail if `ibc.ini` or the grid (`<croco_files_dir>/<croco_grd_prefix>.nc`) is missing, or `$PYTOOLS_DIR`
   is unset.
2. Run `python make_ini.py <abs ibc.ini>` (then `make_bry.py`) with cwd `$PYTOOLS_DIR/prepro` (pytools reads
   `Modules/` relative to it). Log to `make_ini.log` / `make_bry.log` next to `ibc.ini`.
3. Fail if the exit code is non-zero **or** the log contains `ERROR` or `Traceback` (pytools exits 0 after
   both).
4. Find the output: the one `<prefix>*.nc` in `croco_files_dir` written after step 2 started; fail on none
   or several.
5. Boundary file, daily input only: add 0.5 day to `bry_time`; mark `alligator_bry_time_shift_days = 0.5`.
6. [Depth-mean fix](#depth-mean-fix) on both files when `uv_conserv = 1`.
7. [Checks](#checks); fail with the list of problems.

### Depth-mean fix

With `NEW_S_COORD` (file attribute `VertCoordType = NEW`), the unperturbed depth of w-level k is
z0_k · (h + zeta), with

```
z0_k = (hc · sc_w[k] + h · Cs_w[k]) / (hc + h),   sc_w[k] = (k − N) / N,   z0_0 = −1, z0_N = 0
```

so layer k holds a share w_k = z0_k − z0_{k−1} of the column, Σ w_k = 1 for any h. Then, per column:

```
⟨u⟩ = Σ_k w_k u_k          u_k ← u_k − ⟨u⟩ + ubar          (same for v, vbar)
```

h at u- and v-points = mean of the two rho neighbours. Applied to `u, v` (initial) and `u_<edge>, v_<edge>`
for each open edge (boundary). `hc`, `Cs_w` come from the file. Marks `alligator_uv_depth_mean_fix = 1`.
Prints per variable: max |change| and max |u| before → after.

Reference result (gulf_2km_apr, by the per-sim script): initial max |u| 27.405 → 0.758, max |v| 16.133 →
0.832 m/s; boundary u, v changed ≤ 0.014 m/s.

### Checks

| File | Variables | Where | Fails on |
|---|---|---|---|
| initial | `zeta, temp, salt` / `ubar, u` / `vbar, v` | wet rho / u / v points (`mask_rho`) | NaN or \|value\| > 1e30 |
| boundary | `zeta, temp, salt _<edge>` | wet points of each open edge (`obc_dict`) | NaN or \|value\| > 1e30 |
| boundary | `ubar, vbar, u, v _<edge>` | each open edge | all NaN/fill, or constant |
| both | `u, v` (+ `_<edge>`) | as above | \|value\| > 3 m/s after the fix |

The holes these catch: reanalysis cropped too tight (pytools needs ~0.5° past the grid and only checks
coverage; see the croco skill lesson), and anything the fix did not remove. Ranges of `temp, salt, u, v`
are printed.

### Result

```
<croco_files_dir>/
├── ibc.ini                      (input, unchanged)
├── make_ini.log, make_bry.log   (pytools output)
├── croco_ini_<reader>_Y…M….nc   (fixed, checked)
└── croco_bry_<reader>_….nc      (time-shifted, fixed, checked)
```

Tests (per [Tests.md](standards/Tests.md)): the depth-mean fix on a hand-built column (h = 0.001, −0.02, 3,
200 m, expected ⟨u⟩ by hand), idempotence, the time shift once only, the log-error and missing/duplicate
output failures with a fake pytools script, and the checks on files with planted NaN. One `slow` test on
the gulf_2km_apr `ibc.ini` comparing with the reference result above.
