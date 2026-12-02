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
2. River temperature (revised 2026-12-02, user: "fine for now", may revisit): own USGS series where
   measured (Kenai 12.0, Matanuska 7.1, Little Susitna 6.9 °C Aug mean); basin glacier ≥ 5 % → the
   Matanuska series (glacial); < 5 % → the Willow Creek series (8.9: no glacier, no big lake). Nothing
   else gets the Kenai's 12 °C: it is lake-warmed (Skilak Lake). The first rule (nearest gauge) gave
   1,700 m³/s of glacial west Cook Inlet / outer Kenai water the Kenai's 12 °C. Glacier fraction:
   RGI 6.0 accumulated on GloFAS drainage (`data/rivers/gulf_of_alaska/glacier_fraction.py`).
   Gauges: Kenai 9.4 %, Matanuska 10.7 %, Little Susitna 2.3 % (6.9 °C: high snowmelt basin, cold
   without glaciers), Willow 0 %. Four gauges cannot calibrate this; lake-fed Kodiak rivers likely
   run warmer than Willow's.
3. Membership: a river counts if GloFAS's drainage ends it at an end cell inside the model box. No
   distance filter; end cells > 25 km from model water are listed for review (only Turnagain Arm's
   six, ~89 m³/s, whose arm the 4 km grid does not resolve: they go in at the arm's mouth).
4. Which rivers: the largest ones that together carry 90 % of the August GloFAS flow: 146 rivers
   (≥ 6.0 m³/s) of 727 (≥ 1 m³/s, 12,707 m³/s total), in 124 distinct coastal cells.
5. Placement: at the head of a short channel cut into the land (skill lesson), not on the bare coast.

Figures: `glofas_outlets_aug2022.png` (first, peak-based count, superseded), `glofas_river_ends_ldd.png`
(river end cells by sea connection).

## Placement preview (`preview_placement.py`, 2026-12-02)

For checking by eye before any tool spec (user). 148 rivers (90 % of GloFAS's 12,797 m³/s from 733
end cells) → 123 sources (coastal cells); 13,695 m³/s after the USGS replacement. Coastal cell =
water with land directly N/S/E/W (diagonal contact left the Susitna without a land face).
Channels: 2 land cells towards the river's upstream direction, touching no water outside the
coastal cell's 3 × 3; 5 sources left shorter. GloFAS joins the Knik and Matanuska at one end cell
(one source, USGS sum). Outputs: `rivers_preview.png`, `.csv`, `.txt`, `.geojson` (for real maps).

Splits (user, 2026-12-02): the Copper (USGS 5,381 m³/s) is spread evenly over the coastal cells of
its delta front (145.45–144.90W, 60.25–60.50N, the span of its distributary mouths in USGS GNIS;
user: "a pretty evenly spread delta" on their map): 8 cells, 673 m³/s each. The Knik (778) and
Matanuska (332), joined in GloFAS, are two rivers at their GNIS mouths (61.471N 149.406W,
61.497N 149.270W), but both fall in the same coastal cell at the head of the one-cell-wide Knik Arm.
GNIS mouth points: `copper_delta_candidates.png/.geojson` (GNIS file in
`data/rivers/gulf_of_alaska/raw/gnis/`). Now 129 sources.

Temperature and glacier views: `rivers_temps.png`, `rivers_glacier.png`; `temp_C`, `temp_from`,
`glacier_pct` in the CSV and GeoJSON. Glacier fraction of the sources: Prince William Sound and outer
Kenai coast 40–90 %, Copper 22 %, west Cook Inlet 10–30 %, Kodiak / Alaska Peninsula 0–10 %.
