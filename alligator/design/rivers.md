# rivers

**Status:** implemented

## Table of Contents

- [rivers](#rivers)
  - [Table of Contents](#table-of-contents)
  - [Purpose](#purpose)
  - [Scope](#scope)
  - [Background](#background)
  - [Decisions](#decisions)
  - [Design](#design)
    - [Interface](#interface)
    - [Config file](#config-file)
    - [River IDs and overrides](#river-ids-and-overrides)
    - [Behaviour](#behaviour)
    - [Review maps](#review-maps)
    - [Output](#output)
    - [Tests](#tests)

## Purpose

Turn GloFAS river discharge into CROCO river point sources for a model grid: find every river that
reaches the model through GloFAS's own drainage map, keep the largest ones, replace gauged rivers
with gauge records, spread deltas, set river temperature from basin glacier cover, cut a short
channel into the land for each source, and write the runoff file, the croco.in lines, a grid with
the channels, and an initial file patched for the new water cells. Every result is drawn on review
maps for inspection by eye before use, and any automatic choice can be overridden from the config
(judging by eye is part of the workflow, user 2026-12-02). Replaces the prototype
`sims/gulf/04_rivers/preview_placement.py`, which the user reviewed by eye (2026-12-02).

## Scope

Covers selection, flows, temperature, placement and channels, writing CROCO's files, and the
review outputs (map, CSV, GeoJSON).

Does not cover:
- downloads: GloFAS (croco_pytools `download_glofas_river.py`), the GloFAS drainage/upstream-area
  maps, USGS gauge records, GNIS names and RGI outlines are fetched beforehand into the region's
  `data/rivers/<region>/` (its NOTES.md lists how); the tool reads local files only;
- the basin glacier fraction: `data/rivers/<region>/glacier_fraction.py` makes it once per region;
  the tool reads its output;
- the run config (`PSOURCE`, `PSOURCE_NCFILE`, `PSOURCE_NCFILE_TS` in cppdefs.h): per sim;
- boundary files: channels never touch an open edge (Behaviour 6), so they are unchanged.

## Background

GloFAS v4 (checked 2026-12-02, `sims/gulf/04_rivers/NOTES.md`):

| File | Content |
|---|---|
| `cems-glofas-historical` daily NetCDF | `avg_dis` (m³/s), 0.05°, lon 0–360, lat descending; each record is the mean of the previous 24 h, stamped at the end of that day |
| `ldd_glofas_v4_0.nc` | drainage direction, PCRaster keypad coding (1–9, 5 = river end), ocean NaN; same grid |
| `uparea_glofas_v4_0.nc` | upstream area (m²) |

A river's last pixel is a river end (`ldd = 5`) and holds the river's total flow; tributaries end in
their main river (checked: Chitina → Copper, Yentna → Susitna). GloFAS's coastline is coarse: large
rivers often end 1–20 km inland of GloFAS's ocean (Copper 16 km). croco_pytools' outlet finder only
accepts river ends next to GloFAS ocean and missed the Copper, Knik and Susitna.

What CROCO reads (v2.1.3, `get_psource.F`, `get_psource_ts.F`, `read_inp.F`):

| Where | Content |
|---|---|
| runoff file | `qbar_time` (days, units `days since <origin>`), `Qbar(n_qbar, qbar_time)` m³/s; with `PSOURCE_NCFILE_TS`: `temp_src_time`, `temp_src(n_qbar, temp_src_time)` °C, `salt_src_time`, `salt_src` |
| croco.in `psource_ncfile:` | file name, `Nsrc`, then per source `Isrc Jsrc Dsrc qbardir Lsrc(1:NT) Tsrc0(1:NT)`: face indices, `Dsrc` 0 = u-face, 1 = v-face, `qbardir` ±1 = flow along +/− ξ or η, tracer flags and fallback values |

## Decisions

- Chose GloFAS's drainage map over pytools' coastal-pixel outlet finder because the finder misses
  rivers whose GloFAS end lies inland of GloFAS's coast (Copper, Knik) and the drainage map gives
  each river exactly once, at its true end (user, 2026-12-02).
- Chose "a river counts if its end cell lies inside the model box" over a distance cutoff because
  every river end inside the gulf box was a coastal mouth; end cells far from model water (rivers of
  fjords the grid doesn't resolve, e.g. Turnagain Arm) are listed for review, not dropped (user).
- Chose keeping the largest rivers that together carry a share of the flow (default 90 %) over a
  fixed discharge threshold because the user wants the share (2026-12-02).
- Chose gauge records replacing GloFAS for gauged rivers, matched by drainage area, over scaling
  GloFAS because GloFAS ran ~28 % low at three gauges and measured is better than corrected (user).
- Chose basin glacier fraction for river temperature (≥ 5 % → a glacial gauge series, else a
  non-glacial one; own gauge where measured) over "nearest gauge" because the nearest-gauge rule gave
  glacial rivers a lake-warmed temperature (user, 2026-12-02; provisional).
- Chose deltas spread evenly over the coastal cells of a lon/lat range from the config over one
  point because the user's map shows an even delta (Copper); chose explicit mouth points from the
  config for rivers GloFAS joins (Knik/Matanuska) over GloFAS's single end.
- Chose a channel of up to 2 land cells at each source, pointing up the river's GloFAS course, over
  sources on the bare coast because of the skill lesson (plume weaker and thicker on the bare coast).
- Chose channel cells that touch no original water outside the coastal cell's 3 × 3 neighbourhood
  over free channels because a channel must not join another water body; channels of other sources
  may touch and merge (side-by-side channels of a delta make one wide inlet), over treating them as
  other water, because that left 18 sources (4 Copper delta cells) without any channel (2026-12-02).
- Chose reserving every source's own land face (the land cell its face opens from) before any channel
  is cut over cutting in order of size because otherwise a larger neighbour's channel can take it and
  the source's face ends between two water cells, adding no water (8 sources in the prototype).
- Chose holding a series' last value for up to `extend_days` (default 2) past its end, listed as a
  review item, over requiring full coverage because gauge records often stop a day short of the run
  (Matanuska temperature ends 2022-08-31; user, 2026-12-02).
- Chose channel depth = the coastal cell's depth, at least `channel_min_depth` (default 2 m), over
  the land height because a river must not flow into a dry cell.
- Chose writing a new grid file and a patched initial file over editing the inputs in place because
  inputs are shared between runs.
- Chose an offline tool (local files only) over downloading inside it because each source has its own
  login, limits and caching, already handled by pytools or recorded in the data NOTES.md.
- Chose one config file per model (TOML) over many CLI flags because the river setup has lists
  (gauges, deltas, mouths, overrides) that belong with the sim and in git.
- Chose exceptions as overrides in the config, keyed by a stable river ID, over an editable table of
  sources because overrides survive a rerun with new data (another month, a new GloFAS) and each one
  is a reviewable line with its reason; a hand-edited table would be regenerated over (user asked for
  flexible input that still produces CROCO files, 2026-12-02).
- Chose deltas and joined-river mouths as override kinds (`delta`, `mouths`) over special-purpose
  sections because they are exceptions like any other.
- Chose review maps as a required output of every run, plus a `--preview` mode that stops before the
  CROCO files, over maps on request because every source set is inspected by eye before use (user).
- Chose river IDs from the GloFAS end cell (`R` + lat + lon, e.g. `R60.475N144.775W`) over sequence
  numbers because they don't change when the selection or the data change.

## Design

### Interface

```python
alligator.rivers.build(config: Path, out: Path) -> dict   # summary numbers, see Output
```

CLI: `croco-rivers CONFIG OUT_DIR [--preview]` (`alligator/cli/rivers.py`). Exit 0 = done, 1 = error.
Prints the summary and lists review items (end cells far from model water, short channels, overrides
applied). `--preview` writes only the review maps and tables (seconds), for iterating on overrides.

### Config file

TOML, in the sim folder, e.g. `sims/gulf/04_rivers/rivers.toml`:

```toml
grid = "../00_grid_rest/croco_grd.nc"
initial = "../02_currents/croco_ini_mercator_Y2022M08.nc"   # patched for new water cells
glofas = "../../../data/rivers/gulf_of_alaska/raw/glofas/glofas_v4_ALL.nc"
ldd = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/ldd_glofas_v4_0.nc"
uparea = "../../../data/rivers/gulf_of_alaska/raw/glofas_aux/uparea_glofas_v4_0.nc"
glacier = "../../../data/rivers/gulf_of_alaska/glacier_fraction_glofas.nc"
start = "2022-07-31"          # records from the day before the run
end = "2022-09-01"
select_period = ["2022-08-01", "2022-08-31"]   # mean flow used to rank rivers
share = 0.90
origin = "1900-01-01"
channel_cells = 2
channel_min_depth = 2.0       # m
extend_days = 2               # hold a gauge series' last value this many days past its end
wet_reference = "../03_atmosphere/03a_atmosphere/croco_surf.nc"   # optional: carve drying coasts
carve_max_cells = 6           # farthest always-wet cell a carve may reach

[[gauge]]                     # replaces GloFAS for the river it matches
name = "Copper"
usgs = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00060_2022-07-25_2022-09-05.json"
site = "15214000"
lat = 60.6717
lon = -144.7447
area_km2 = 62237.5

[temperature]
series = "../../../data/rivers/gulf_of_alaska/raw/usgs/dv_00010_2022-07-25_2022-09-05.json"
own = { "15266300" = 5231.8, "15284000" = 5335.4, "15290000" = 160.6 }   # site = area km2
glacial_site = "15284000"     # Matanuska
non_glacial_site = "15294005" # Willow Creek
glacial_fraction = 0.05
salinity = 0.0

[review]                      # extra zoom windows for the maps (the whole grid is always drawn)
zoom = [ { name = "Cook Inlet", lon = [-154.5, -149.0], lat = [59.0, 61.7] },
         { name = "Prince William Sound + Copper", lon = [-149.0, -144.0], lat = [59.7, 61.4] },
         { name = "Kodiak + Shelikof", lon = [-156.0, -151.5], lat = [56.5, 59.2] } ]
label_min_flow = 30           # m3/s: label sources at least this big on zooms

[[override]]                  # see River IDs and overrides
river = "R60.475N144.775W"    # Copper
delta = { lon = [-145.45, -144.90], lat = [60.25, 60.50] }
why = "user: evenly spread delta on the map (2026-12-02)"

[[override]]
river = "R61.475N149.325W"    # GloFAS joins the Knik and Matanuska
mouths = [ { name = "Knik", lat = 61.4708, lon = -149.4064, up_lat = 61.4256, up_lon = -148.6319, gauge = "15281000" },
           { name = "Matanuska", lat = 61.4969, lon = -149.2697, up_lat = 61.7908, up_lon = -147.4853, gauge = "15284000" } ]
why = "two rivers with own mouths and gauges"
```

### River IDs and overrides

Every river end gets an ID from its GloFAS end cell: `R<lat>N<lon>W` (3 decimals, e.g.
`R60.475N144.775W`). IDs are printed on the review maps (zooms), in `sources.csv` and in the GeoJSON,
so an exception can name the river it applies to. A source (coastal cell) is named after its largest
river.

`[[override]]` entries, applied in config order after the automatic choices; each needs `river` (or
`add`) and `why`. Several keys can be combined in one entry.

| Key | Effect |
|---|---|
| `drop = true` | remove the river (even if above the share cut) |
| `keep = true` | keep the river even if below the share cut |
| `add = { name, lat, lon, up_lat, up_lon }` | a river GloFAS lacks, entering near lat/lon (needs `flow`) |
| `flow = { scale = 1.3 }` / `{ constant = 50.0 }` / `{ gauge = "<site>" }` / `{ file = "x.csv" }` | replace or scale the flow (CSV: `date,m3s`) |
| `temperature = { constant = 6.5 }` / `{ gauge = "<site>" }` / `{ file = "x.csv" }` | replace the temperature (CSV: `date,C`) |
| `coast = { lat, lon }` or `{ j, i }` | use the coastal cell nearest this point / this cell |
| `channel = 0..n` or `channel = [[j, i], ...]` | channel length, or exact channel cells (checked: land, connected, not touching other water) |
| `delta = { lon = [a, b], lat = [c, d] }` | spread the river evenly over the coastal cells in the range |
| `mouths = [ { name, lat, lon, up_lat, up_lon, gauge? }, ... ]` | split the river into these mouths; flows from their gauges, else GloFAS split evenly |
| `merge_into = "<id>"` | add this river's flow to another river's source |

An override naming an ID that doesn't exist, or a combination that contradicts itself (`drop` with
`flow`), stops the run before anything is written. Every applied override is listed in `SOURCES.md`
with its `why`.

### Behaviour

1. Read and check the config: files exist, `start` < `end`, record dates covered by GloFAS and every
   gauge series, `share` in (0, 1]. A series ending (or starting) at most `extend_days` short of the
   period is held at its last (first) value and listed as a review item; more than that fails. Fail
   before writing anything.
2. River ends: every `ldd = 5` cell inside the grid's box with mean flow ≥ 1 m³/s over
   `select_period`; rank by that mean; keep the largest until their sum reaches `share` of the total.
3. Gauges: for each `[[gauge]]`, take the GloFAS pixel within 2 pixels of the gauge whose upstream
   area is closest to `area_km2`, follow the drainage to its end cell; that river's daily flow becomes
   the gauge's (m³/s from ft³/s). Gauges matching the same end cell are added. Stop if a gauge
   matches no selected river or its area differs by more than 20 %.
4. Overrides (see River IDs and overrides), in config order.
5. Coastal cell: for every other river, the model water cell with land directly N, S, E or W that is
   nearest its end cell. Rivers in the same coastal cell share it; their flows add, temperatures are
   flow-weighted.
6. Channel: first, for every source, reserve its land face: the land cell directly N, S, E or W of
   its coastal cell that points most up-river. Then, largest source first, cut up to `channel_cells`
   land cells from the reserved cell onwards (the reserved cell is the first channel cell), each next
   cell the 4-neighbour land cell pointing most towards a point ~10 km up the river's GloFAS course
   (largest-upstream-area inflow). A channel cell may not be another source's reserved cell, may touch
   no original model water outside its coastal cell's 3 × 3, and must be ≥ 3 cells from an open edge;
   it may touch or join other sources' channels. The land cell beyond each channel's head is kept
   land (it carries the face). Shorter channels are listed; a source with no valid face stops the run,
   except (added 2026-12-03 for the gulf 2 km Copper delta, while the user was away; PENDING USER
   REVIEW): if all its land faces are reserved by other sources (a concave corner of a delta row:
   two coastal cells share one land cell), a source holding one of them that has another free face
   (by the same up-river rule) moves there, and the blocked source takes the freed cell. Only
   reached where the run used to stop, so earlier builds are unchanged. Delta cells (same addition):
   only the cells that can each get a land 4-neighbour of their own are used (largest matching of
   cells to distinct land cells); a cell whose only land cells another delta cell needs is dropped
   and the river's flow is spread over the rest (gulf 2 km Copper: two cells at a concave corner
   with one shared land cell). The 4 km gulf build is byte-identical with both additions.
6a. Carve (only with `wet_reference`, a run on the same grid with `zeta` per record; added
   2026-12-02 after the 1-day gulf run, user: option A): a source whose coastal cell is dry
   (`zeta` < −900, CROCO's −999 under `WET_DRY`) in any record gets a path cut to the nearest
   always-wet cell (wet in every record and at least `channel_min_depth` deep: in the gulf the
   Knik's coastal cell, 1.7 m above mean sea level, stayed wet in 03a as a perched pond and
   drained once a neighbour was carved towards it): the shortest N/S/E/W path through model water (ties: the deepest wet cell).
   The coastal cell and the path cells (not the wet cell) are deepened to that cell's depth
   (≥ `channel_min_depth`; never made shallower); its channel then takes the carved coastal cell's
   depth. No wet cell within `carve_max_cells` stops the run. Why: on tidal flats the "first water
   cell" is mud for most of the tide; in the 1-day gulf run the Copper's 8 coastal cells (h −3 to
   −4.6 m) were wet 0–4 of 24 h and the river ponded 3–4 m above sea level behind them.
7. Source face: the face between the channel's head cell and the land cell beyond it on the channel's
   line (`Dsrc`, `Isrc`, `Jsrc`), `qbardir` pointing into the channel; with no channel, the face
   between the coastal cell and its land neighbour towards the river.
8. Temperature per river: own gauge series if listed in `own` (matched as in 3); else basin glacier
   fraction (end cell) ≥ `glacial_fraction` → `glacial_site` series, else `non_glacial_site`.
   Salinity `salinity`.
9. Times: GloFAS records at the middle of their day (end stamp − 12 h); USGS daily means at noon.
   Linear interpolation onto daily records at noon from `start` to `end`.
10. Review maps and tables (see Review maps). With `--preview`, stop here.
11. CROCO files. Write everything to a temporary folder, then move into `OUT_DIR` (must not exist).

### Output

```
OUT_DIR/
├── croco_runoff.nc          # qbar_time, Qbar, temp_src(_time), salt_src(_time), runoff_name
├── croco_in_psource.txt     # the psource_ncfile: block for croco.in
├── croco_grd_rivers.nc      # grid copy: channel cells wet (mask_rho/u/v/psi), h carved (6a) + channels
├── croco_ini_rivers.nc      # initial copy: carved cells take their wet cell's values (sea level:
│                            #   a dry cell's is pinned at its mud surface), then new water cells
│                            #   take their coastal cell's
├── sources.csv              # per source: flow (mean over select_period), GloFAS flow, names, cells,
│                            #   channel length, temperature and its origin, glacier %, km end→coast,
│                            #   carved cells and depth
├── sources.geojson          # sources, channel cells, GloFAS river ends and courses
├── map_sources.png          # whole grid + zooms: sources sized by flow, channels, GloFAS courses
├── map_temperature.png      # same views, sources coloured by mean temperature, marker = its origin
├── map_glacier.png          # same views, sources coloured by basin glacier fraction
├── flow_distribution.png    # ranked river flows, the share cut, gauge vs GloFAS for gauged rivers
└── SOURCES.md               # inputs (paths, sizes, SHA-256), config copy, review items, version
```

### Review maps

Drawn every run (also `--preview`), as the user has been checking them: the whole grid plus every
`[review] zoom` window; model water and land; channel cells (yellow); carved cells (magenta); GloFAS course of each river (last ~10 km)
and the line from its end cell to its source; sources as circles with area ∝ mean flow over
`select_period`. Zoom labels: flow (m³/s), temperature (°C), river ID, for sources ≥ `label_min_flow`;
overridden sources outlined in a separate colour. `sources.geojson` holds the same for real basemaps
(geojson.io, Google Earth): per source flow, temperature and origin, glacier %, IDs, channel length,
overrides applied.

`build()` returns: rivers found, rivers kept, sources, total flow (GloFAS and after gauges), short
channels, review items.

### Tests

`alligator/tests/test_rivers.py`, no network (the tool has none). Small synthetic world: a 0.05° LDD
with three rivers (one with a tributary, one ending inland of the coast, one into a different sea),
discharge and upstream area consistent with it, a 6 × 8 model grid. Expected values by hand:
- selection: tributary not counted; the share cut keeps the right rivers; end cell outside the box
  dropped;
- gauge match by area; two gauges on one end cell add; a 20 % area mismatch stops;
- delta split evenly; mouths replace the joined river;
- coastal cell needs edge contact (a diagonal-only cell is not coastal);
- channel: points up-river, never touches other original water, stops ≥ 3 cells from an open edge;
  side-by-side sources (a delta row) each keep a channel and a land→water face, channels may merge;
- series ending 1–2 days early are held (review item); 3 days early fails;
- source face indices and `qbardir` for channels going N, S, E, W;
- temperature: own gauge, glacial, non-glacial;
- times: GloFAS end-of-day stamp → noon; interpolation;
- overrides: each key on the synthetic world (drop, keep, add, flow, temperature, coast, channel,
  delta, mouths, merge_into); unknown ID and contradictory keys stop the run; listed in SOURCES.md;
- IDs: stable when the share or the period changes;
- carve: a cell wet throughout but shallower than `channel_min_depth` is not a target;
- carve: drying coastal cells deepened along the shortest path to the nearest always-wet cell (ties:
  deepest), never shallower; channels follow the carved depth; carved cells take the wet cell's
  initial values; none within `carve_max_cells` stops; no `wet_reference` → no carve; a reference on
  another grid stops;
- `--preview` writes the maps and tables and no CROCO file;
- outputs: CROCO variable names and units, grid masks consistent (`mask_u = mask_rho[i]·mask_rho[i+1]`),
  new water cells in the initial file equal their coastal cell; nothing written on failure.

Once by hand after building: a 1-day gulf run with the sources, checking each source freshens its
channel (sign and face convention right) and `MAIN: DONE`.
