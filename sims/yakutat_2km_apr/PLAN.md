# yakutat_2km_apr: plan

The Yakutat tag group's central month is April 2021: 16 tags, 462 tag-days, 5-95 % of positions 145.4-137.1W, 57.4-59.9N (sandbox/tags, median tag-day).

Asked by the user (2026-12-17): "if you can get through most or all of these sims that'd be incredible". That covers the remaining tag groups except Bering (skipped), with Wales last. ERA5 is OK'd where HRRR-AK has no data. Choices below follow the peninsula_2km_sep precedents and are logged for review.

- Box 147.0-135.5W, 56.5-60.5N, all four edges open: the north edge crosses Prince William Sound water at 147-146W, the east edge the inside passages.
- Bathymetry `data/bathymetry/yakutat`: ETOPO 2022 + Zimmermann CGOA 100 m + GMRT multibeam cells (no new grids downloaded; CGOA reaches about 134W).
- Tides (FES crop), GLORYS daily Mar 31 - May 2 2021, HRRR-AK Mar 31 21:00 - May 1 00:00.
- Rivers: GloFAS v4 Mar-May 2021 + USGS gauges in the box (Alsek at Dry Bay, Situk, Italio, Dangerous R, Salmon R at Gustavus, Chilkat, Klehini).
- Same physics, cppdefs and freezing patch as the peninsula; month Apr 1 → Apr 30 23:00 with hourly 3D u, v.
