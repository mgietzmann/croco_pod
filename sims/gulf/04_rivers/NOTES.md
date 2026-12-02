# 04 rivers

Fifth step of the gulf model: river freshwater as point sources (`PSOURCE_NCFILE`), on top of 03
(atmosphere + currents + tides). Being planned with the user, 2026-12-02.

## Data

- Discharge: GloFAS v4.0 historical (`cems-glofas-historical`, daily, 0.05°, "consolidated"),
  2022-07 → 09, in `data/rivers/gulf_of_alaska/raw/glofas/` (pytools `download_glofas_river.py`,
  `glofas.ini` there). Variable `avg_dis`; each record is the mean of the previous 24 h, stamped at the
  end of that day (`valid_time` 2022-07-02 00:00 = mean of 07-01). Longitudes 0–360.
- Drainage: GloFAS v4.0 auxiliary `ldd_glofas_v4_0.nc` (flow direction, 5 = river end) and
  `uparea_glofas_v4_0.nc`, from ECMWF's "GloFAS auxiliary data" page
  (`https://confluence.ecmwf.int/download/attachments/242067380/<file>`), in `raw/glofas_aux/`
  (`SHA256SUMS`). Same 0.05° grid as the discharge (checked: identical lon/lat over the crop).
- Gauges: USGS NWIS daily values, August 2022 (m³/s): Copper 5,381 (Million Dollar Bridge), Knik 778,
  Kenai 464, Matanuska 332. Susitna: no gauge data after 2014 (Susitna Station) / 2021-08-15
  (Sunshine). Water temperature measured (daily mean, Aug): Kenai 12.0, Willow Cr 8.9, Matanuska 7.1,
  Little Susitna 6.9 °C; not at the Copper or Knik.

## Findings

- pytools' GloFAS outlet finder (`read_river_netcdf` with `Qmin`) is not usable here: it accepts only
  river ends next to GloFAS's ocean and found 69 small streams (366 m³/s), missing the Copper, Knik
  (their GloFAS ends are 13–19 km inland of GloFAS's coastline) and Susitna (reason not found).
- With the drainage map every river has exactly one end cell, which holds the river's total flow.
  Tributaries end in their main river (checked: Chitina → Copper end cell, Yentna → Susitna end cell),
  so no river is counted twice. Rivers draining to Bristol Bay (Kvichak 918, 327 m³/s, …) end west of
  the box.
- GloFAS vs USGS, August 2022 mean: Copper 0.72, Knik 0.71, Kenai 0.73 (daily correlation 0.73–0.76):
  GloFAS ~28 % low. Matanuska not comparable (its gauge is too close to the Knik's at 0.05°).

## Decisions (user, 2026-12-02)

1. GloFAS for every river, checked against USGS gauges; USGS series replace GloFAS for the gauged
   rivers (Copper, Knik, Kenai, Matanuska); others raw GloFAS (no scaling).
2. River temperature: USGS where measured; others to be decided (Copper and Knik have none).
3. Membership: a river counts if GloFAS's drainage ends it at an end cell inside the model box. No
   distance filter; end cells > 25 km from model water are listed for review (only Turnagain Arm's
   six, ~89 m³/s, whose arm the 4 km grid does not resolve: they go in at the arm's mouth).
4. Which rivers: the largest ones that together carry 90 % of the August GloFAS flow: 146 rivers
   (≥ 6.0 m³/s) of 727 (≥ 1 m³/s, 12,707 m³/s total), in 124 distinct coastal cells.
5. Placement: at the head of a short channel cut into the land (skill lesson), not on the bare coast.

Figures: `glofas_outlets_aug2022.png` (first, peak-based count, superseded), `glofas_river_ends_ldd.png`
(river end cells by sea connection).
