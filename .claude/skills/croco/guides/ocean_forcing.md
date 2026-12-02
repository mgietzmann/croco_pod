# Guide: large-scale currents (ocean initial and boundary forcing)

Two parts:

- **Part 1, the ocean data:** a global ocean reanalysis (T, S, u, v, sea level) cropped to the region,
  for the period of interest. Fetched per period and used by every model of that region.
- **Part 2, currents in a model:** initial and boundary files for one grid, then runs that check the
  large-scale circulation comes in and stays.

## Part 1: ocean data

Lives in `data/ocean/<region>/` at the repository root, so any sim can refer to it:

```
data/ocean/<region>/
├── NOTES.md          # product, dataset ids, periods fetched, box, checks
├── fetch_<source>.py # download, rerun-safe
├── logs/             # download logs (git-ignored)
└── raw/<source>/     # the files (git-ignored)
```

Git tracks only `*.md` and `*.py`.

### 1.1 Choose the product (with the user)

| Record for each candidate | Why |
|---|---|
| Resolution, horizontal and vertical | features smaller than ~4 grid cells of the source are not in it; the model makes its own |
| Daily or monthly means | boundary currents change over days: daily for currents; monthly is enough for an at-rest profile |
| Period covered, and reanalysis vs forecast | the dates of the run must be inside it |
| Variable names (e.g. `thetao`, `so`, `uo`, `vo`, `zos`) | pick a croco_pytools reader that matches (`readers.jsonc`) |
| Sea-level reference (geoid, model mean) | its mean is not tide-gauge MSL (2.6) |
| What time a daily mean is stamped at | decides a 12 h shift of the boundary times (2.2) |
| Where its land mask differs from the grid's | estuaries and fjords the source calls land are filled by extrapolation (2.6) |
| Access and licence | login, limits |

GLORYS12 (Copernicus Marine, 1/12°, 50 levels, daily) is the default here; a login comes from
`croco-copernicus-login`.

### 1.2 Fetch

- Box: **the grid plus ≥ 0.5°, use 1°.** croco_pytools pads the grid by 6 × max(source, grid spacing)
  and interpolates with the points around each cell; with less, it leaves the grid's outer ring NaN
  without an error (SKILL.md lessons).
- Dates: the run period plus one record before and after, so the boundary can be interpolated at the
  start and end.
- All depths. Record dataset id, version, size and time in NOTES.md.

## Part 2: currents in a model

Lives in the sim, e.g. `sims/<model>/<nn>_currents/`, with `ibc.ini`, `make_inputs.py`,
`analyze.py`, NOTES.md and one subfolder per run step (2.4).

### 2.1 Decide (with the user)

| Decision | Why |
|---|---|
| Tides on or off in the first run | without tides the model compares cleanly with the source, which has none; tides back in the next run |
| `M3_FRC_BRY` (stock COASTAL: off) | on: the source's u, v at each level at the edges, so a sheared current comes in with its shear. Off: only the depth-mean flow and T/S come in, and the 3D velocity at the edge radiates out from the interior. "M2" = depth-mean flow, "M3" = flow per level; w is never prescribed |
| `SPONGE` (stock: on) | damps the mismatch between the source and the model's bathymetry at the edges; it also touches the tide near the edges |
| Boundary nudging (`nudg_cof` in croco.in) | stock (inflow T 1 d, momentum 3 d) unless there is a reason |
| Output | history hourly 2D; `AVERAGES` daily (compare with the source's daily means, same centring); `OUTPUTS_SURFACE` hourly for the movie. Hourly 3D only if needed (several GB per 10 days) |
| Run dates | real dates inside the fetched period; the same dates as the tide step keep the tide comparison |

### 2.2 Initial and boundary files (`ibc.ini`, `make_inputs.py`)

croco_pytools `make_ini.py` and `make_bry.py`, one `ibc.ini` for both:

- Run them from `$PYTOOLS_DIR/prepro`, like `make_tides.py`; they read the grid from the output folder
  (symlink `croco_grd.nc` there).
- `[Sigma_Params]` = the grid's (N, θs, θb, hc); `[Times]` with `use_calendar = True`, origin 1900;
  `obc_dict` = the open edges; `croco_bry_format = FULL` for one file over the period.
- Input file name = `ibc_dir/ibc_prefix_<ini_filedate><ibc_extension>`; `ini_idx` picks the record
  (0-based) for the initial state; the initial time is `[Times]` start.
- Daily means stamped 00:00 but centred at noon: shift the boundary times +12 h after `make_bry.py`.
- CROCO interpolates the boundary records linearly in time every step (`get_bry.F`, `set_bry_tile`):
  no jumps between days. The run's start and end must lie between two records.
- **Check both files before running**: no NaN or fill value on any wet cell of the initial file or
  any open-edge value of the boundary file; times and record count; T, S, u, v ranges. pytools may
  finish without an error and still write NaN. `make_inputs.py` in `sims/gulf/02_currents` does all
  of this and stops on failure.
- Cells above mean sea level (wetting and drying): pytools starts them just wet (zeta = −h + 0.2 m).

### 2.3 Run config

Change from the previous step: `FRC_BRY` with `Z_`, `M2_`, `M3_`, `T_FRC_BRY`; croco.in `initial`
and `boundary` point to the new files. Mark each change in cppdefs.h with the step name. Tides, if on,
are added to the boundary values by CROCO as before (see `guides/tides.md`).

### 2.4 Steps

Agree any outputs beyond 2.5's headline in NOTES.md first. Short test (2 days) first.

1. **Currents only**: source initial + boundary, no tides. As long as the source period allows
   (a month showed adjustment, spin-up and drift that 10 days did not).
2. **Currents + tides**: same, `TIDES` on.

### 2.5 Checks

Headline, every run: **do the currents show up and stay?**

1. **Surface current maps**, model daily mean vs source daily mean, side by side, at days 1, 5, 10, 20
   and the last.
2. **Transport through a few sections across the main currents**, daily, model vs source (same
   depth band in both). First check that the two agree at day 1: that tests the initial state and the
   transport calculation at once.
3. **Movie**: surface temperature and surface speed with arrows, hourly.

Diagnostics, reported when off: `MAIN: DONE`, s/step; area-mean depth-mean kinetic energy over time
(spin-up: does it level off?); 25 h mean of area-mean sea level (an instant is the tide's phase);
max |ubar| in a band per open edge; rms T and S vs the source at the surface and at depth, per day;
max vertical Courant number. With tides: the tide checks of `guides/tides.md`, and tide gauges with
the mean model − gauge difference removed.

What one case showed (gulf, 4 km, GLORYS12, August): the main slope current kept its path and speed
all month and followed the source's changes, mostly within ~1 Sv; one section ran 2–4 Sv strong;
kinetic energy rose to ~2× in ~2 weeks, then fell; without surface fluxes, surface T and S drifted
from the source by ~1 °C and ~0.7 in a month, 200 m by 0.2 °C; tides unchanged.

### 2.6 Things to expect

- **Inner estuaries and fjords** where the source has land: pytools extrapolates from the nearest
  source values; the model then makes its own (density-driven) flow there. Not real circulation
  until tides and rivers are in.
- **Mean sea level vs tide gauges**: the model's mean follows the source's sea level, which is not
  gauge MSL; the coast can also sit higher where a coastal current needs it. Compare gauges with the
  mean removed.
- **Surface drift** from the source grows without surface heating and freshwater: the atmosphere step
  fixes it.

## Diagnosing

| Symptom | Look at |
|---|---|
| NaN on the grid's outer ring (initial file) or all-NaN boundary file | source crop too small (1.2) |
| Steady, depth-uniform ring over a steep seamount near an edge, not in the source | the at-rest stratified test there (sigma pressure-gradient error); the edge and the source currents may add to it (not separated) |
| Gauge rms jumps but the tide looks right | a mean offset: remove the mean |
