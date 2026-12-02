# hrrr_ak

**Status:** implemented

## Table of Contents

- [hrrr_ak](#hrrr_ak)
  - [Table of Contents](#table-of-contents)
  - [Purpose](#purpose)
  - [Scope](#scope)
  - [Background](#background)
  - [Decisions](#decisions)
  - [Design](#design)
    - [Interface](#interface)
    - [Sources](#sources)
    - [Fields](#fields)
    - [Behaviour](#behaviour)
    - [Cache](#cache)
    - [Output](#output)
    - [Tests](#tests)

## Purpose

Build a CROCO bulk-forcing file (`BULK_FLUX`, read from a file, not `ONLINE`) on a model grid from
NOAA's HRRR-Alaska (3 km) for a period: hourly wind, air temperature, humidity, radiation,
precipitation and sea-level pressure. Downloads only the fields needed, by byte range, from NOAA's
public archive, and keeps them in a cache. HRRR-Alaska resolves the coastal gap winds and barrier
jets that ~25 km reanalyses smooth out; no tool in croco_pytools reads it.

## Scope

Covers listing and downloading HRRR-Alaska surface fields for a period, stitching the 3-hourly runs
into an hourly series, regridding from HRRR's polar stereographic grid to a CROCO grid (winds rotated
to the grid), unit conversion to what CROCO's bulk code reads, and writing the bulk file.

Does not cover:
- the CROCO run config (`BULK_FLUX`, `BULK_LW`, `READ_PATM`, …): decided per sim, see the
  sim's NOTES.md;
- ERA5 or other atmospheric products: croco_pytools `download_era5.py` + CROCO `ONLINE` for ERA5;
  others get their own doc if needed;
- sea ice (HRRR `ICEC`), waves, river runoff;
- HRRR CONUS: a different domain and archive layout.

## Background

HRRR-Alaska, checked 2026-12-02 on the public bucket (read-only requests):

| | |
|---|---|
| Archive | `https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.<YYYYMMDD>/alaska/`, no login |
| Runs | every 3 h (`t00z`, `t03z`, …, `t21z`); hourly forecasts `f00`…`f18`+ |
| Surface file | `hrrr.t<HH>z.wrfsfcf<NN>.ak.grib2` (~88 MB) + `.idx` text index (~10 kB): one line per field, `n:byte_offset:d=<run>:<VAR>:<level>:<time>:` |
| Grid | GRIB2 template 3.20, polar stereographic, 1299 × 919, 3 km, LaD 60°N, LoV 225°E (135°W), first point 41.613°N 185.117°E, sphere r = 6 371 229 m; u, v relative to the grid (flag table 3.3, bit 5 = 1) |
| Coverage | the gulf grid + 1° (157–143°W, 53–62.7°N) lies ≥ 53 cells inside the domain |
| Record | operational since 2018; August 2022: all 264 runs (07-31 to 09-01) have f01–f03 |
| Time labels | `TMP`, `UGRD`, `DSWRF`, … in `fNN`: instantaneous at run + NN h; `APCP` in `fNN`: both `0-NN hour acc` and `(NN-1)-NN hour acc` |

What CROCO's bulk code reads from a file (v2.1.3, `get_bulk.F`, `bulk_flux.F`, `init_scalars.F`):

| Name | Content | Unit CROCO expects | Note |
|---|---|---|---|
| `bulk_time` | time | days, units attribute `days since <origin>` | with `USE_CALENDAR` the origin is read from the units |
| `tair` | 2 m air temperature | °C | |
| `rhum` | 2 m humidity | relative humidity as a fraction | `spec_hum`: values ≥ 2 are read as specific humidity in g/kg |
| `radsw` | net shortwave, positive down | W m⁻² | |
| `radlw` | net longwave, **positive up** | W m⁻² | read without `BULK_LW` (`hflw = -radlw`) |
| `radlw_in` | downward longwave | W m⁻² | read with `BULK_LW`; CROCO adds the upward part from the model SST |
| `prate` | precipitation rate | **cm/day** | scaled by `0.01/86400` (`get_bulk.F` 386); the `units` text in `init_scalars.F` says kg m⁻² s⁻¹, the code wins |
| `uwnd`, `vwnd` | 10 m wind along the grid's ξ, η | m s⁻¹ | on rho points |
| `patm` | sea-level pressure | Pa | read with `READ_PATM` |

CROCO interpolates the records linearly in time, as for the boundary file.

## Decisions

- Chose HRRR-Alaska over ERA5 because the user wants the coastal wind detail from the start
  (2026-12-02); ERA5 is ~15 × 28 km here and blurs gap winds and barrier jets.
- Chose f01, f02, f03 of each 3-hourly run over f00 because the precipitation and the flux fields are
  forecast quantities with nothing accumulated at f00, and over longer leads because the newest run is
  the closest to the observations. Consequence: hour 0 of the series comes from the previous day's 21z
  run (f03).
- Chose byte-range downloads of the needed fields (from `.idx`) over whole files because they are ~8 MB
  of ~88 MB per hour (~6 GB instead of ~70 GB for a month).
- Chose downloading each field for the whole HRRR-Alaska domain and caching it raw over a cropped
  cache because a GRIB2 field is one compressed block (no spatial byte ranges) and no archive service
  subsets 2022 on the server; the raw cache (~6 GB per month vs ~0.7 GB cropped) serves any later
  Alaska box without a new download (user, 2026-12-02).
- Chose one connection, requests one after another (stdlib `http.client`, keep-alive) over parallel
  downloads because it is fast enough for a public bucket and needs no new dependency.
- Chose ecCodes (`eccodes` + `eccodeslib` wheels, added with cfgrib by `uv add`, 2026-12-02), read
  one message at a time through its API, over parsing GRIB2 by hand because packing, bitmaps and
  templates are not worth re-implementing, and over cfgrib/xarray because each cached file holds
  exactly one message.
- Chose relative humidity as a fraction (`RH`/100) for `rhum` over specific humidity in g/kg because
  CROCO reads any value under 2 as a fraction: dry winter air (< 2 g/kg) would be misread.
- Chose writing both `radlw` (= `ULWRF` − `DLWRF`) and `radlw_in` (= `DLWRF`) over one of them because
  the `BULK_LW` choice belongs to the run config, not the tool.
- Chose `radsw` = `DSWRF` − `USWRF` (HRRR's own albedo) over `DSWRF` with a fixed albedo because CROCO
  applies none and HRRR's upward flux is already consistent with its surface.
- Chose sea points only (`LAND` = 0, each land point filled from the nearest sea point) before
  interpolating over plain bilinear because 2 m temperature, humidity and wind over land differ from
  over water, and coastal model cells would mix them in.
- Chose bilinear interpolation in HRRR's x/y (`pyproj` with HRRR's sphere) over nearest point because
  the grids are similar (3 vs ~4 km) and bilinear avoids a blocky field.
- Chose rotating the winds twice, HRRR grid → east/north → model grid (`angle` in the grid file), over
  assuming either grid is east/north because both may be rotated (HRRR's is, by `lon − 225°`).
- Chose one output file per call (hourly, the whole period) over monthly files because CROCO reads one
  bulk file per run.
- Chose stopping on any missing run or field over filling gaps because a gap should be a visible
  decision for the user, not a silent interpolation.

## Design

### Interface

```python
alligator.hrrr_ak.build(
    out, *, grid, start, end, margin=1.0, cache=None, origin="1900-01-01",
) -> Path   # the bulk file
```

| Argument | Meaning |
|---|---|
| `out` | output NetCDF file (must not exist) |
| `grid` | CROCO grid file: target points, mask, `angle` |
| `start`, `end` | first and last hour (UTC, `YYYY-MM-DD[THH]`); records every hour in between, both included |
| `margin` | degrees around the grid kept when cropping HRRR (enough for interpolation at the edges) |
| `cache` | `None` = `<workspace>/.cache/hrrr_ak` |
| `origin` | `bulk_time` origin; must match the run's time axis (the initial file) |

CLI: `croco-hrrr-ak OUT --grid FILE --start DATE --end DATE [--margin DEG] [--cache DIR]
[--origin DATE]` (`alligator/cli/hrrr_ak.py`). Exit 0 = done, 1 = error. Prints progress per day and
the record count.

### Sources

For valid hour `T`: run `R = T − k` h with `k ∈ {1, 2, 3}` and `R` a multiple of 3 h; file
`hrrr.<R:%Y%m%d>/alaska/hrrr.t<R:%H>z.wrfsfcf0<k>.ak.grib2`, fields located through its `.idx`
(byte range = this line's offset to the next line's offset − 1).

### Fields

| HRRR field (level, time label in `f0k`) | → CROCO | Conversion |
|---|---|---|
| `TMP` (2 m above ground, `k hour fcst`) | `tair` | K − 273.15 |
| `RH` (2 m above ground) | `rhum` | % / 100 |
| `DSWRF`, `USWRF` (surface) | `radsw` | `DSWRF − USWRF` |
| `DLWRF`, `ULWRF` (surface) | `radlw`, `radlw_in` | `ULWRF − DLWRF`; `DLWRF` |
| `APCP` (surface, `(k-1)-k hour acc`) | `prate` | kg m⁻² per hour (= mm) × 2.4 → cm/day |
| `UGRD`, `VGRD` (10 m above ground) | `uwnd`, `vwnd` | rotated (see Behaviour 5) |
| `MSLMA` (mean sea level) | `patm` | Pa as is |
| `LAND` (surface) | — | sea/land mask for Behaviour 4 |

Radiation and the state fields are instantaneous at `T`; precipitation is the total over `T−1 h`…`T`
and is written at `T` (half an hour late; accepted, see Decisions on f01–f03).

### Behaviour

1. Check the arguments before any network use: `out` does not exist; `start` ≤ `end`, whole hours;
   grid file readable, grid + margin inside the HRRR-Alaska domain.
2. For each valid hour, find run and lead (Sources). For each `.idx` not cached, download it; find
   every field of the table by variable, level and time label; stop if one is missing or listed twice.
3. Download each field's byte range not already cached (one connection, keep-alive), check its length
   against the index and that it starts with `GRIB` and ends with `7777`; write `.part`, then rename.
4. For each hour: read the fields with ecCodes; crop HRRR's x/y to the grid + margin; fill land points
   (`LAND` = 1) of every field except `LAND` from the nearest sea point.
5. Winds: rotate HRRR grid-relative (u, v) to east/north with the polar stereographic angle
   `lon − 225°`; then to the model grid with its `angle`
   (`u_ξ = u_e cos θ + v_n sin θ`, `v_η = −u_e sin θ + v_n cos θ`).
6. Interpolate every field bilinearly from HRRR x/y to the model's rho points (model lon/lat →
   HRRR x/y with `pyproj`, the HRRR sphere). Convert units (Fields).
7. Write the file to a temporary name next to `out`, then rename. Stop and leave nothing if any hour
   fails.

### Cache

```
<workspace>/.cache/hrrr_ak/              # `.cache/` is git-ignored
└── hrrr.<YYYYMMDD>/alaska/
    ├── hrrr.t<HH>z.wrfsfcf0<k>.ak.grib2.idx
    └── hrrr.t<HH>z.wrfsfcf0<k>.ak/<VAR>_<level>.grib2   # one GRIB2 message per field
```

Mirrors the remote paths; a cached field is reused when its length matches the index. The cache holds
raw HRRR (not regridded), so another grid or period reuses it.

### Output

One NetCDF file, CROCO's bulk layout:

```
dimensions: xi_rho, eta_rho, bulk_time (unlimited)
bulk_time(bulk_time)              days, units "days since <origin>"
tair, rhum, radsw, radlw, radlw_in, prate, uwnd, vwnd, patm (bulk_time, eta_rho, xi_rho)
global attributes: source runs and leads (first/last run), grid file, alligator version, date
```

Plus `<out>.sources.md`: period, runs used (`R`, `k` per hour), cache paths, field list, conversions.

### Tests

`alligator/tests/test_hrrr_ak.py`. **No test contacts the HRRR bucket** ([Tests.md](standards/Tests.md)):
an autouse fixture makes `http.client` connections fail; download tests use a fake connection serving
small synthetic GRIB2 messages and `.idx` files written with ecCodes; the real bucket was checked by
hand once (Background). Cases, with expected values by hand:
- run/lead choice: 00:00 → previous day 21z f03; 01:00 → 00z f01; 03:00 → 00z f03;
- `.idx` parsing: byte ranges; missing field or time label → error; duplicate → error;
- downloaded range: wrong length or no `GRIB`/`7777` → error, `.part` not renamed; cache reused (fake
  not called twice);
- unit conversions: 273.15 K → 0 °C; RH 80 → 0.8; APCP 1 kg m⁻² in 1 h → 2.4 cm/day; net LW sign;
- wind rotation: a grid-relative (1, 0) at lon 225°E stays (1, 0) east; at 180°E rotates 45°; model
  `angle` 30° rotates back;
- land fill: a land point takes its nearest sea neighbour's value;
- interpolation: a field linear in x and y is reproduced exactly at model points;
- output: variable names, units attributes, `bulk_time` units, nothing written when an hour fails.

Once by hand after building, recorded in the PR: wind direction and speed at a few NOAA NDBC buoys in
the gulf against the built file, so a rotation sign error can't hide behind tests written with the
same mistake.
