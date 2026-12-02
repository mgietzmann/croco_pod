# Guide: tides

Two parts:

- **Part 1, the tide data:** a tide atlas (heights and currents per wave), cropped to the region.
  Built once and used by every model of that region.
- **Part 2, tides in a model:** a tide forcing file for one grid, then runs that add the tide to the
  open boundaries and check it against the atlas and tide gauges.

## Part 1: tide data

Lives in `data/tides/<region>/` at the repository root, so any sim can refer to it:

```
data/tides/<region>/
├── NOTES.md           # atlas choice, waves, units, checks
├── SOURCES.md         # remote files, sizes, checksums (written by croco-aviso-tides)
├── <atlas>_h/<wave>.nc
├── <atlas>_u/<wave>.nc
├── <atlas>_v/<wave>.nc
└── logs/              # download and crop logs (git-ignored)
```

Git tracks only `*.md`: the `.nc` files come back with one command. Global downloads go to
`.cache/` (git-ignored) so a new crop does not download them again.

### 1.1 Choose the atlas (with the user)

Present the candidates in a table; the user picks.

| Record for each candidate | Why |
|---|---|
| Resolution, and whether heights reach the coast (some atlases have an "extrapolated" product) | coarse or masked atlases leave the coastal grid cells empty |
| Whether it has currents, and at what resolution | `UV_TIDES` needs them; heights and currents may come from different versions |
| Waves available | the 8 main ones (M2 S2 N2 K2 K1 O1 P1 Q1) are the usual minimum |
| Units (cm or m, cm/s or m/s) and phase convention | pytools converts by the `units` attribute: check it is there |
| Longitude convention (0–360 or −180–180) | must match the grid (1.3) |
| Access: registration, protocol, connection limits | some providers allow only 1–2 connections: never download in parallel |
| Licence | can we use and keep it |

FES (AVISO+) is the default here: `croco-aviso-tides` downloads and crops it.

### 1.2 Download

- `croco-aviso-tides --grid <croco_grd.nc> <out>` (credentials in `.secrets/aviso.env`,
  git-ignored; see its spec in `alligator/design/aviso_tides.md`). HTTPS (THREDDS) is much faster
  than SFTP. It resumes broken downloads and checks size and SHA-256.
- `<out>` must be a new folder: to rebuild, write `data/tides/<region>.new`, compare, then swap it in.
- Expect hours for the global files (several GB at ~1 MB/s). Run it detached so closing VS Code does
  not stop it.
- Tests never touch the provider: see `alligator/design/standards/Tests.md`.

### 1.3 Crop

Grid box plus a margin (1°), longitudes written in the **grid's** convention: pytools only wraps
longitudes for global data. Check each wave: amplitude and phase finite on every wet grid cell.
Atlas currents are often missing at coastal cells; pytools fills them when it builds the forcing file
(Part 2): check there that no wet cell is left without a value.

## Part 2: tides in a model

Lives in the sim, e.g. `sims/<model>/<nn>_tides/`, one subfolder per run step (2.5).

### 2.1 Decide (with the user)

| Decision | Why |
|---|---|
| Waves | all the atlas offers, unless the user wants fewer |
| Run dates | the tide's phase depends on the date: use the real dates of the period that matters |
| Run length | one month separates M2, S2, N2, K1, O1; K1/P1 and S2/K2 need ~183 days. Not needed if the atlas and gauges are the check |
| `TIDES_MAS` (stock COASTAL) | CROCO updates the sea-level nodal correction every step: right for runs of months or more, same result for short runs. The tide file must be built for it (2.2) |
| `POT_TIDES` (off in stock COASTAL) | the Moon and Sun pulling on the water inside the box (M2 potential 3.7–5.7 cm over one 12° × 7.7° box). Its own step if wanted |
| `TIDERAMP` | ramps the tide in over about one day (tanh): skip that day in comparisons |
| Open edges, `SPONGE` | which edges are open; sponge off first to see what the open edges do |

### 2.2 The tide forcing file (`tides.ini` → `croco_tide_*.nc`)

croco_pytools `make_tides.py`:

- Run it from `$PYTOOLS_DIR/prepro`: `cd $PYTOOLS_DIR/prepro && python make_tides.py <abs path>/tides.ini`.
  It reads `./Modules/tides.txt` relative to the working directory.
- It reads the grid from the folder it writes to: symlink `croco_grd.nc` there.
- **It exits 0 on errors.** Check the log for `ERROR` and that the file exists.
- For `TIDES_MAS`: `use_calendar = True`, `is_correction_ssh = False`, `is_correction_uv = True`,
  origin 1900-01-01, start date = the run's start (pytools `tuto.tide.rst`, warning). Without
  `TIDES_MAS` the nodal corrections must be in the file instead. A mismatch counts them twice or not at all.
- Turn on the tidal potential in the file even if `POT_TIDES` is off: it only makes the file a bit bigger
  (not tested: a run with `POT_TIDES` on).

### 2.3 How the tide gets into the run

Checked in the CROCO source (v2.1.3):

- **CROCO adds the tide only to the boundary arrays**: sea level to `zetabry_*` with `Z_FRC_BRY`,
  currents to `ubarbry_*`/`vbarbry_*` with `M2_FRC_BRY` (`clm_tides.F`). Without `FRC_BRY` the tide never
  enters. `ANA_BRY` sets the boundary value to the model's own edge value, so the tide is added to that
  each step: not used here.
- So every tide run needs a **boundary file** (`croco_bry.nc`), even at rest: zeta = ubar = vbar = 0,
  the run's T/S on the open edges, at two times bracketing the run. Later boundary currents replace the
  zeros in the same file.
- **The clock comes from the initial file**, not croco.in: `origin_date` is ignored
  (`WARNING: Unrecognized keyword: origin_date  --> DISREGARDED.`), and the origin is read from the
  time units of the initial file (`Origin date of time axis` in the log). With `ANA_INITIAL` the origin
  becomes `start_date` instead (`read_inp.F`). We always used an initial file with `scrum_time` in
  days since 1900.

### 2.4 Time step and numerics

Tidal currents are much faster than anything in the at-rest tests, so dt that worked at rest may not
work here. Find it in the 2-day test (2.5), output every step if it blows up.

- **dt.** The first thing to change. In one case (4 km, NDTFAST 40), dt 240 s blew up at hour 29 in a
  deep, fast channel beside tidal flats: sea level flipped sign every step and grew ~15 % per step.
  dt 120 s fixed it (see SKILL.md lessons).
- **Barotropic filter (`M2FILTER_*`).** How the fast (2D) steps are averaged into each slow (3D) step.
  Stock COASTAL is `M2FILTER_NONE`. `M2FILTER_POWER` (a power-law averaging filter) damped the
  2·dt oscillation above but only delayed the blow-up (hour 29 → 47.6). At the dt that works, the two
  gave the same sea level to ~1 cm over 10 days. Keep stock; don't use the filter to fix a blow-up.
- **`VADV_ADAPT_IMP`** (adaptive implicit vertical advection, Shchepetkin 2015). The part of the vertical
  velocity above a Courant threshold is handled implicitly, so a vertical Courant number > 1 no longer
  limits dt. It forces splines vertical advection for momentum and tracers. Where flats flood and drain,
  the vertical Courant number gets large (26.6 in one case, upper flats, h ~ −1 m), because the layers
  are very thin. With uniform T/S it barely mattered (sea level rms difference 0.0 cm at 7 of 8 points,
  max speed difference 0.12 m/s) and that run was stable without it. Turned on before adding
  stratification, where vertical advection carries T and S across the flats; the stratified run was
  stable (10 days). Not tested: the stratified run without it.
- The history `omega` with `VADV_ADAPT_IMP` is the sum of the explicit and implicit parts
  (`wrt_his.F`), so the vertical Courant number computed from it is still the flow's.

### 2.5 Steps

Every tide run gets the two standard outputs (2.6); agree any others in NOTES.md before the run. Short test (2 days) first, then 10 days.

1. **Barotropic tide**: uniform T/S, at rest + tide. The result is the depth-mean tide alone and
   compares cleanly with the atlas.
2. **Tide + stratification**: the at-rest stratified profile from the grid tests, in the initial
   and boundary files. Watch for blow-ups and what the tide does to the stratification.

### 2.6 Checks

**Always, on every tide run** (no need to agree them first):

1. **Sea level vs the atlas** at a few points: next to an open edge, in deep water, and at the coastal
   places that matter. Build the atlas prediction from the tide data (utide `FUV` for nodal factors and
   astronomical arguments) and compare range, std ratio, rms, lag and correlation, skipping the
   `TIDERAMP` day. **Check the prediction first** next to an open edge: correlation ~1.000, lag 0. That
   also checks the model clock and the nodal settings.
2. **Movie**: sea level (left) and depth-mean speed with current arrows (right), hourly.

Then, as agreed for the run:

| Output | How |
|---|---|
| `MAIN: DONE`, s/step | log |
| Max vertical Courant (\|ω\| dt / Hz) and where | hourly `omega`; flats and thin layers first |
| Dry area over the spring–neap cycle | ±999 in zeta |
| Max \|ubar\| within ~10 cells of each open edge | edges should not invent currents |
| Sea level vs tide gauges | NOAA CO-OPS (US): hourly observed and NOAA's prediction, datum MSL, GMT; model cell = nearest cell wet ≥ 95 % of the time. Observed − prediction = the weather part the model doesn't have |
| With stratification | T/S outside the initial range; bottom − top density (tidally mixed area) before and after |

Expect the open coast within a few % of the atlas and gauges. Narrow inlets and sounds can be 10–15 %
off at a few km resolution; places only a channel narrower than a cell reaches can't be resolved.

## Diagnosing

| Symptom | Look at |
|---|---|
| No tide at all | `FRC_BRY` + `Z_`/`M2_FRC_BRY`, the boundary file, `TIDES` in the right config block |
| `make_tides.py` "ran" but no file | its log: `ERROR`, working directory, longitude convention |
| Sea level flips sign every step in one deep, fast channel, then `STEP2D` blow-up | smaller dt (2.4, SKILL.md lessons); `M2FILTER_POWER` only delays it |
| Vertical Courant ≫ 1 on flats | `VADV_ADAPT_IMP` (2.4) |
| Large u − ubar in a shallow, fast strait | the bottom-friction profile, not baroclinic flow |
