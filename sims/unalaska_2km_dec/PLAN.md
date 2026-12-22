# unalaska_2km_dec: plan

The Unalaska tag group's central month is December 2017: 13 tags, 325 tag-days, 5-95 % of positions 169.1-159.7W, 54.2-57.6N (sandbox/tags, median tag-day; the busiest month is November 2017).

Asked by the user (2026-12-17): get through the remaining tag-group sims. ERA5 atmosphere (user OK 2026-12-17: Dec 2017 predates the HRRR-AK archive).

- Box 171.0-158.5W, 52.5-58.5N, all edges open. The south edge was first 53.0N, which cut through Umnak and Samalga Pass, so it was moved to 52.5N.
- Bathymetry `data/bathymetry/unalaska`: ETOPO 2022 + Zimmermann CGOA, AI (with the over-land drop), WGOA + GMRT multibeam cells; raw files hard-linked from alaska_peninsula. No Bering shelf survey grid: the shelf north of the Aleutians is ETOPO + GMRT.
- Tides (FES crop), GLORYS daily Nov 30 2017 - Jan 2 2018, ERA5 hourly (`data/atmosphere/era5`).
- Rivers: GloFAS v4 Nov 2017 - Jan 2018. The only USGS gauge with December 2017 data is Russell C near Cold Bay (discharge + temperature), used as in the peninsula.
- Same physics, cppdefs and freezing patch as the peninsula (the freezing clamp matters more in December). Month Dec 1 → Dec 31 23:00 with hourly 3D u, v.
