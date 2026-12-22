# sitka_2km_jul: plan (domain shared with wales_2km_jun)

- Sitka tag group, central month July 2022: 15 tags, 392 tag-days, 5-95 % of positions 137.8-129.8W, 51.6-58.5N.
- Wales tag group, central month June 2022: 8 tags, 228 tag-days, 134.1-129.1W, 50.7-55.1N.

One grid covers both (sandbox/tags, median tag-day).

Asked by the user (2026-12-17): get through the remaining tag-group sims, with Wales last. Choices follow the peninsula precedents and are logged for review.

- Box 139.0-128.5W, 50.0-59.0N, all edges open (the east edge crosses BC inlets and the inside passages).
- Bathymetry `data/bathymetry/southeast`: ETOPO 2022 (N60W150 + N60W135, the latter downloaded) + Zimmermann CGOA (outer coast north of ~56.5N) + GMRT multibeam cells. No Canadian survey grid.
- Atmosphere: **ERA5**. HRRR-AK's grid stops near 52N / 128.5W (checked with its projection), so it misses all of Wales and southern Sitka. The user OK'd ERA5 for Unalaska, and the same reason applies here; flagged for review.
- Tides (FES crop), GLORYS daily May 31 - Aug 2 2022 (one file for both months).
- Rivers: GloFAS v4 May-Aug 2022 + USGS gauges (18 discharge, 13 temperature; BC rivers on GloFAS only).
- Same physics, cppdefs and freezing patch as the peninsula; NP 3 × 4 (tall domain). Month Jul 1 → Jul 31 23:00 with hourly 3D u, v. Wales: the same grid, its own folder, Jun 1 → Jun 30 23:00.
