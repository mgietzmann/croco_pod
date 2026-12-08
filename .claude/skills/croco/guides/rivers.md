# Guide: rivers (freshwater point sources)

Two parts:

- **Part 1, the river data:** daily discharge for every river reaching the region's coast, the
  drainage map that says where each river ends, gauges to check and replace it, and what sets each
  river's temperature.
- **Part 2, rivers in a model:** point sources on one grid (`croco-rivers`), the run config, and runs
  that check each source works and where the fresh water goes.

## Part 1: river data

Lives in `data/rivers/<region>/` at the repository root:

```
data/rivers/<region>/
├── NOTES.md              # sources, periods, checks
├── glofas.ini            # croco_pytools download_glofas_river.py config
├── glacier_fraction.py   # basin glacier fraction on the GloFAS grid
├── logs/
└── raw/
    ├── glofas/           # daily discharge
    ├── glofas_aux/       # drainage map (ldd) and upstream area, SHA256SUMS
    ├── usgs/             # gauge discharge and water temperature (NWIS daily values)
    ├── gnis/             # named river mouths (for overrides)
    └── rgi/              # glacier outlines
```

Git tracks `.md`, `.py`, `.ini`.

### 1.1 Discharge

- **GloFAS v4.0 historical** (`cems-glofas-historical`, consolidated, daily, 0.05°), with pytools
  `download_glofas_river.py`; needs an ECMWF EWDS token (`.secrets/`, the dataset licence accepted on
  its page first). Variable `avg_dis`; each record is the mean of the previous 24 h, **stamped at the
  end of that day**; longitudes 0–360.
- Period: the run plus a day before and after.
- **The drainage map, not the outlet finder.** pytools' outlet finder only accepts river ends next to
  GloFAS's own ocean; in the gulf it missed the Copper, Knik and Susitna (ends 13–19 km inland of
  GloFAS's coastline) and found 69 small streams instead. Use GloFAS's `ldd` (5 = river end) and
  `uparea`: every river has exactly one end cell holding its total flow, tributaries end in their main
  river (no double counting).

### 1.2 Gauges

- USGS NWIS daily values (discharge `00060`, water temperature `00010`) for the gauged rivers.
- Match a gauge to its GloFAS river by **upstream area**, not distance: the pixel within ~2 pixels of
  the gauge whose upstream area is closest to the gauge's drainage area, then follow the drainage to
  its end.
- **Compare GloFAS with the gauges** over the period (mean ratio, daily correlation) and record it.
  Gulf, August 2022: GloFAS ~28 % low (ratio 0.71–0.73, correlation 0.73–0.76). Decide with the user
  whether gauges replace GloFAS where they exist, and whether ungauged rivers are scaled (gulf: not
  scaled).

### 1.3 Temperature

Rivers are not one temperature. Glacier-fed water is cold; lake-fed water is warm. The gulf rule
(provisional): a river's own gauge series where measured; otherwise basin glacier fraction ≥ 5 % → a
glacial gauge's series, < 5 % → a non-glacial one. Not the nearest gauge: that gave a lake-warmed
gauge's 12 °C to 1,700 m³/s of glacial water. Basin glacier fraction = RGI outlines rasterised and
accumulated along the drainage map (`glacier_fraction.py`; check: accumulated area / GloFAS upstream
area ≈ 1 at the large river ends). Salinity 0.

## Part 2: rivers in a model

Lives in the sim, e.g. `sims/<model>/<nn>_rivers/`: `rivers.toml` (the `croco-rivers` config with
overrides), the tool's output folders, the run folders, the analysis scripts and NOTES.md.

### 2.1 Decide (with the user)

| Decision | Why |
|---|---|
| Which rivers | rank river ends inside the grid's box by mean flow; keep the largest that together carry a share of the total (gulf: 90 % → 148 of 733 rivers, ≥ 6 m³/s). No distance filter; list ends far from model water for review |
| Gauges replace GloFAS? Scale the rest? | 1.2 |
| Temperature rule | 1.3 |
| Splits | a delta spread over the coastal cells of its front; rivers GloFAS joins but with their own mouths and gauges split at their mouths (named mouths: GNIS) |
| Placement | at the head of a short channel cut into the land, not on the bare coast (SKILL.md lessons) |
| Drying coasts | carve coastal cells that dry (2.3) |

Look at the placement on a map before anything is built: the user judges by eye.

### 2.2 Build the sources: `croco-rivers`

`croco-rivers CONFIG OUT_DIR [--preview]` (`alligator/design/rivers.md`). From one TOML config it
selects the rivers, applies gauges and overrides, places each source, cuts the channels, carves drying
coasts, and writes the runoff file, the croco.in `psource_ncfile` block, a grid and initial-file copy
with the channels, review maps (sources, temperature, glacier fraction), CSV/GeoJSON and SOURCES.md.

- River IDs (`R<lat>N<lon>W`, from the GloFAS end cell) are stable, so overrides can name rivers:
  `drop`, `keep`, `add`, `flow`, `temperature`, `coast`, `channel`, `delta`, `mouths`, `merge_into`,
  each with a `why`.
- **Coastal cell** = model water with land directly N, S, E or W (a diagonal-only contact gives no
  land face).
- **Channels**: each source's land face is reserved first, then channels are cut largest source
  first, never touching other original water; the face is at the channel head. Channels of
  neighbouring sources may merge; two sources sharing one land face → a `merge_into` override.
- `--preview` writes only the maps and tables (seconds): iterate the overrides on it.

### 2.3 Drying coasts: carve

On tidal flats the "first water cell" is mud for much of the tide. Gulf, first 1-day run: 28 sources
(6,321 of 13,694 m³/s) entered coastal cells that dried part of the tide; the Copper's 8 coastal cells
(3–4.6 m above mean sea level) were wet 0–4 of 24 h and the river ponded 3.4–3.9 m above sea level
behind them. Also: **the initial sea level of a dry flat is pinned at its mud surface**, and channels
copying it start ponded.

`wet_reference` = a run on the same grid with hourly sea level (e.g. the previous step's surface file):
a source whose coastal cell dries in it is cut through to the nearest always-wet cell **at least
`channel_min_depth` deep** (a cell wet only as a perched pond doesn't count: a neighbour's carve drained
the Knik's), deepened to that cell's depth; carved cells take that cell's initial values.
`carve_max_cells` limits the reach; past it the run stops, so a long carve is a decision (gulf: upper
Knik Arm, 15 cells to 5.4 m, user: "the channel is what we want here").

The wet reference only knows the tides it saw. gulf_2km carved from a 3-day run (Aug 1–4, 2022); in the
15-day 04c, the spring tides of days 8–11 dried one Susitna delta cell (4 h) and took the surface salinity
below 0 in 3 cells (6 h, minimum −2.27) at the Copper and Susitna deltas. For a run longer than the
reference, take a reference that covers the spring tides of the run.

Before a run longer than the wet reference, find the spring tides offline from the tide file
(`sims/gulf_2km_apr/01_tides/springs.py`: synthesis of the FES constituents, checked against model sea
level) and compare the reference's daily range with the run's largest.

### 2.4 Run config

Change from the base: `PSOURCE`, `PSOURCE_NCFILE` (stock `PSOURCE_NCFILE_TS` follows: time-varying
T and S); param.h `Msrc` ≥ the number of sources (stock 30); croco.in grid and initial file → the
`*_rivers.nc` copies, and the `psource_ncfile` block from `croco_in_psource.txt`. Keep `PSOURCE_MASS`
off. End the run before the bulk file's last record (SKILL.md lessons).

### 2.5 Steps

Agree outputs beyond 2.6's headline in NOTES.md first.

1. **1 day: does each source work?** (`check_sources.py`)
2. **10 days**, then **a month** overnight: where the fresh water goes, and what it drives.

### 2.6 Checks

Headline: **does each source freshen its own channel, does the fresh water arrive in the budget, and
where does it go?**

1. **Per source, 1 day**: surface salinity at the channel head and coastal cell, start → end. A
   backwards face pulls water out and its head never freshens. Output velocity at a source face is
   masked (land face), so the sign test goes through salinity; small creeks are lost in the noise of
   the water around them.
2. **Coastal cells that dry, and head sea level** (ponding).
3. **Freshwater budget** against the inflow (below: how).
4. **Plume maps**: surface salinity with rivers, without (the base), and the difference; movie of
   surface salinity with current directions (25 h means show the drift under the tide).
5. **Against the ocean source** (e.g. GLORYS), the whole run: surface salinity maps and rms on the
   shelf; it is coarse near the coast and has its own runoff, so a reference, not the truth there.
6. **The coastal current**: cross-shore sections of salinity and alongshore velocity, with and without
   rivers, and the thermal-wind check (shear predicted from the density gradient vs the model's).
7. **Estuaries**: box budgets (below), salinity at spots up the estuary vs the source.

**How to measure fresh water**: content = Σ V (1 − S/S0) with **one reference salinity S0** (e.g. 33)
for every cell; run minus base, minus the same at the start (initial files). A reference that varies
from cell to cell (e.g. the base run's salinity) counts salt that the run's circulation moves
differently as freshwater (gulf: 1.24–1.34 × the inflow; one S0: 0.96). Day 1 holds the spin-up of the
new geometry (channels, carved flats): use the change after day 1. Skip dry cells (written −999).

**How to measure exchange in a tidal estuary**: box budgets, not section fluxes. What left a basin =
river inflow into it − change in its freshwater content. Tidal flows through a section dwarf the river
signal (gulf Forelands: ±1.5×10⁶ m³/s vs ~4×10³), and means of hourly or daily records over runs that
hold no whole number of tidal cycles leave residuals of thousands of m³/s.

What one case showed (gulf, 4 km, 128 sources, 13,695 m³/s, August 2022): the budget closed (0.96);
the Copper plume stayed on its delta front; by late August a density-driven coastal jet (~0.3 m/s,
thermal-wind consistent) formed at Seward; upper Cook Inlet kept ~72 % of its river water for the
month while GLORYS's stayed steady, and the mid inlet turned ~4 saltier than GLORYS.

### 2.7 Things to expect

- **Narrow estuaries on a coarse grid.** Arms a few km wide become a cell wide; the grid's depth is the
  cell average with the banks and flats (land capped before averaging), so a 10–60 m channel can
  become flats above mean sea level (gulf: upper Knik Arm, 4 km grid). Their tides come out too small
  (gulf: Anchorage range 6.75 m vs 11.03 observed) and their exchange too weak.
- **Little horizontal mixing.** With `TS_DIF2` and `tnu2 = 0`, only the advection scheme's numerical
  diffusion mixes horizontally. It is active locally but carried ~no salt across the gulf's Forelands
  (as an eddy diffusivity ~0, against ~1,800 m²/s the budget needs). A uniform `TNU2` = 1000 m²/s
  doubled the export but salted the shelf, diffused the coastal fresh band offshore and strengthened
  the slope currents; `TS_DIF_SMAGO` would give only ~130 m²/s there. Measure it with the salt
  budget (`DIAGNOSTICS_TS`; with WENO5 the numerical diffusion is the residual, SKILL.md lessons).
- **Salinity vs the ocean source drifts** near large rivers; the source is not the truth near the coast.

## Figures to show the user

The user judges these by eye; make each one at its step and show it before moving on.

| Step | Figure | Judges |
|---|---|---|
| 1.1 | map of GloFAS river ends in the box, coloured by sea connection, sized by flow (gulf: `glofas_river_ends_ldd.png`) | which rivers exist and where they reach the sea |
| 1.2 | daily discharge, gauge vs GloFAS, per gauged river (`flow_distribution.png`) | how far GloFAS is off, and whether gauges should replace it |
| 1.3 | sources coloured by temperature and by basin glacier fraction (`map_temperature.png`, `map_glacier.png`) | the temperature rule |
| 2.1–2.2 | placement: whole grid + zooms, channels, carved cells, GloFAS courses, labels (`map_sources.png`); the GeoJSON on a real basemap. Redo with `--preview` after every override change | deltas, mouths, merges, channels |
| 2.3 | for a carve longer than a few cells: model depth vs the fine source bathymetry along the carve path, with hours wet in the reference run (gulf: `knik_bathy.png`) | whether to carve, and how far |
| 2.6.1 | per-source zooms of surface salinity over the first day, dry cells grey (`check_sources_<zoom>.png`) | each source freshens; ponding behind dry coasts |
| 2.6.4 | surface salinity with rivers, without, and the difference; movie of surface salinity with 25 h mean current directions | where the plumes go |
| 2.6.5 | surface salinity vs the ocean source on several days; along a standard line, salinity by day and distance from the coast | drift from the source |
| 2.6.6 | cross-shore sections: salinity with alongshore velocity contours, with/without rivers and vs the source (`coastal_current*.png`) | the fresh wedge and the current it drives |
| 2.6.7 | estuary box budgets (river water kept vs put in), salinity maps vs the source, and the salt-budget map (`cook_exchange.png`, `compare_cook.png`, `salt_budget.png`) | the estuary's exchange |

## Diagnosing

| Symptom | Look at |
|---|---|
| A big river missing from the sources | pytools' outlet finder; use the drainage map (1.1) |
| A source's head never freshens | backwards face or `qbardir` (2.6.1); its coastal cell dry (2.3) |
| River water ponds metres above sea level | the coastal cell dries; the initial sea level pinned on a dry flat (2.3) |
| "Fresh water" more than the rivers put in | a per-cell reference salinity, or dry cells (−999) in the sums (2.6) |
| Thousands of m³/s "net" through an estuary section | tidal residual: use box budgets (2.6) |
| Estuary keeps its river water, down-estuary too salty | the exchange: resolution of the estuary, its tides, horizontal mixing (2.7) |
