# Guide: atmosphere (surface wind, heating and freshwater through bulk formulas)

Two parts:

- **Part 1, the atmosphere data:** hourly surface fields for the region and period (wind, air
  temperature, humidity, radiation, precipitation, pressure), turned into a CROCO bulk file on one grid.
- **Part 2, the atmosphere in a model:** the run config, and runs that check the surface drift is fixed
  and that the currents and tides survive.

## Part 1: atmosphere data

Lives in `data/atmosphere/<region>/` at the repository root (notes, check scripts, logs, small raw
files such as buoy records). The raw model fields go in a cache (`<workspace>/.cache/<source>/`); the
bulk file is per grid and lives in the sim step that uses it.

```
data/atmosphere/<region>/
├── NOTES.md          # source, periods built, checks against observations
├── check_buoys.py    # winds in the bulk file vs NOAA NDBC buoys
├── logs/             # build logs (git-ignored)
└── raw/ndbc/         # cached buoy files (git-ignored)
```

### 1.1 Choose the product (with the user)

| Record for each candidate | Why |
|---|---|
| Resolution | coastal gap winds and barrier jets are a few km wide; a ~25 km reanalysis smooths them out |
| Hourly or coarser, analysis or forecast | wind events last hours; forecast fields (fluxes, precipitation) need a lead time > 0 |
| Period and archive | the run dates must be covered with no missing hours (a gap stops the build) |
| Which fields exist | wind, 2 m T and humidity, net or downward short- and longwave, precipitation, sea-level pressure |
| A tool that reads it | croco_pytools covers ERA5 (with CROCO `ONLINE`); anything else needs its own (alligator) |

Used so far: **NOAA HRRR-Alaska** (3 km, 3-hourly runs, f01–f03 stitched into an hourly series) via
`croco-hrrr-ak` (`alligator/design/hrrr_ak.md`), chosen over ERA5 (~15 × 28 km there) for the coastal
wind detail. Byte-range downloads of the needed fields only: ~6 GB raw per month, one connection.

### 1.2 What CROCO's bulk code reads from a file (v2.1.3)

| Name | Content | Unit | Trap |
|---|---|---|---|
| `bulk_time` | time | days, `days since <origin>` | origin = the run's (initial file's) |
| `tair` | 2 m air temperature | °C | |
| `rhum` | 2 m humidity | **fraction** (0–1) | values ≥ 2 are read as specific humidity in g/kg: write RH/100, not g/kg (dry air < 2 g/kg would be misread) |
| `radsw` | net shortwave, + down | W m⁻² | CROCO applies no albedo: write down − up |
| `radlw` | net longwave, **+ up** | W m⁻² | read only without `BULK_LW` |
| `radlw_in` | downward longwave | W m⁻² | read with `BULK_LW`; CROCO computes the upward part from the model SST |
| `prate` | precipitation | **cm/day** | `get_bulk.F` scales by 0.01/86400; the units text in `init_scalars.F` is wrong |
| `uwnd`, `vwnd` | 10 m wind along the grid's ξ, η | m s⁻¹ | rotate by the grid's `angle`; the source grid may be rotated too |
| `patm` | sea-level pressure | Pa | read with `READ_PATM` |

CROCO interpolates the records linearly in time. **End the run at least one record before the file's
last** (a run ending on the last record stopped 2 steps short; SKILL.md lessons).

### 1.3 Build and check

- Fields over the sea only: fill land points from the nearest sea point before interpolating, so
  coastal cells don't get over-land temperature, humidity and wind.
- Period: the run plus at least one record before the start and one after the end.
- **Check the winds against buoys** (`check_buoys.py BULK GRID`): mean direction difference, speed
  ratio, speed correlation, hours with both speeds > 3 m/s. A rotation error shows as an offset of
  tens of degrees that changes across the domain; a few degrees and a speed ratio near 1 (10 m model
  vs ~4 m buoy height) is fine. Gulf, August 2022: direction +3 to +15°, speed ratio 0.85–1.19,
  correlation 0.61–0.91 (best in open water, worst in Prince William Sound).
- Record source, period, size, build time and the check in NOTES.md.

## Part 2: atmosphere in a model

Lives in the sim, e.g. `sims/<model>/<nn>_atmosphere/`, with NOTES.md, the bulk file (git-ignored),
the analysis scripts and one subfolder per run step.

### 2.1 Decide (with the user)

| Decision | Why |
|---|---|
| Base run | the last validated step (e.g. currents + tides): the atmosphere is the one change |
| `BULK_FLUX` on, `ONLINE` off | the bulk file is already on the model grid; `ONLINE` interpolates raw (e.g. ERA5) files at run time instead |
| `BULK_LW` (stock: off) | on: downward longwave from the file, upward from the model's own SST, so longwave stays consistent as the model SST departs from the source's |
| `READ_PATM` + `OBC_PATM` (stock: on) | air pressure in the model (inverse barometer, ~1 cm/hPa), so sea level compares with observed, not only predicted, gauge levels; check whether the boundary source's sea level already includes it |
| `GUSTINESS` (stock: on) | keep |
| Run length | a short test, then ~10 days to see it doesn't collapse; long runs overnight |

### 2.2 Run config

Change from the base (mark each in cppdefs.h with the step name):

- `BULK_FLUX` on, `ONLINE` off, `BULK_LW` as decided.
- **`ANA_SMFLUX`, `ANA_SRFLUX`, `ANA_SSFLUX` off.** `ANA_SMFLUX` is still called under `BULK_FLUX`
  (`get_vbc.F`) and would overwrite the wind stress with the analytical one; the others would replace
  shortwave and the freshwater flux.
- croco.in: `bulk_forcing: filename` → the bulk file.
- Daily averages also hold wind stress and the surface fluxes: auxiliary flags in **`read_inp.F`'s
  order** (… Wstr UWstr VWstr Shflx Swflx rsw rlw lat sen), not the croco.in header's (SKILL.md lessons).
- `end_date` at least one bulk record before the file's last (SKILL.md lessons).
- Re-measure the rank count for speed: bulk formulas add work per step (gulf: 6 ranks 2× faster than 2,
  identical kinetic energy).

### 2.3 Steps

Agree outputs beyond 2.4's headline in NOTES.md first.

1. **Smoke test**, a few hours with a short test bulk file: catches broken paths and missing variables
   (it caught a broken grid symlink).
2. **2-day test**, then **~10 days** (longer overnight).

### 2.4 Checks

Headline: **does the atmosphere fix the surface drift, and do currents and tides survive?**

1. **Surface T and S vs the ocean source, rms per day**, next to the run without atmosphere (and at
   ~200 m, which should not change).
2. **Model SST vs measured water temperature at buoys** (NDBC `WTMP`, hourly): mean and rms per buoy,
   this run vs the run without atmosphere.
3. **Movie**: SST and surface currents, with the wind from the bulk file, hourly.
4. **Daily-mean surface flux maps**: net heat, shortwave, longwave, latent, sensible, wind stress.
   The avg file may hold no net heat flux despite its flag: net = sum of the four.
5. The tide and currents checks of the earlier steps (`guides/tides.md`, `guides/ocean_forcing.md`),
   and gauges vs observed sea level with the mean removed.

Diagnostics as before: `MAIN: DONE`, s/step, kinetic energy, max |ubar| per open edge, 25 h mean sea
level, max vertical Courant number.

What one case showed (gulf, 4 km, HRRR-Alaska, 10 days of August 2022, on currents + tides): surface T
rms vs GLORYS 0.47 °C on day 10 (0.62 without atmosphere), S unchanged (0.63, needs rivers); 200 m
unchanged; SST vs buoys better at 4 of 6; 10-day mean fluxes over water: net +83 W m⁻², shortwave +134,
longwave −26, latent −23, sensible −1; wind stress mean 0.09 N m⁻²; tides unchanged; 25 h mean sea level
−0.13 → −0.03 m (the inverse barometer).

### 2.5 Things to expect

- **Salinity does not improve** with precipitation alone near a coast fed by rivers: that is the
  rivers step.
- **Mean sea level shifts** by the inverse barometer once `READ_PATM` is on.
- **Vertical Courant numbers can jump on tidal flats** (gulf: 5.5 → 30.7 on the upper Cook Inlet flats):
  stable with `VADV_ADAPT_IMP`.
- **Sheltered waters** (sounds, fjords): the source's winds are weakest there against buoys; expect the
  largest SST errors near them.

## Diagnosing

| Symptom | Look at |
|---|---|
| Wind stress looks analytical (uniform, or zero) | `ANA_SMFLUX` still defined (2.2) |
| `GET_BULK - ERROR: requested time record … exceeds the last available` near the end | the bulk file ends at `end_date`: it needs a record past it (1.2) |
| Humidity or evaporation wildly off in dry air | `rhum` written as g/kg below 2, read as a fraction (1.2) |
| Precipitation flux 10⁴–10⁵ × too big or small | `prate` not in cm/day (1.2) |
| Wind direction off by tens of degrees, growing across the domain | a missing rotation (source grid or model `angle`) (1.3) |
| Net heat flux missing from the avg file | sum shortwave, longwave, latent, sensible (2.4) |
