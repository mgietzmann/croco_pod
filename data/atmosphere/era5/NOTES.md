# ERA5 atmosphere

Hourly ERA5 single-level fields, converted to the CROCO bulk file format that croco-hrrr-ak writes. It is used where HRRR-Alaska has no data:
- Unalaska, Dec 2017: before the HRRR-AK archive starts in 2018;
- Sitka (Jul 2022) and Wales (Jun 2022): south of HRRR-AK's grid. The grid's south edge is near 52N at 135W, and its east edge near 128.5W at 50N (checked with the HRRR-AK projection, 2026-12-17).

User OK for ERA5 on Unalaska, 2026-12-17. The same reason (no HRRR data) applies to Sitka and Wales; that one is logged for the user's review.

- `era5_fetch.py NAME W S E N FIRST_DAY LAST_DAY`: CDS `reanalysis-era5-single-levels`, two requests per month (instantaneous and accumulated) plus the land-sea mask. The token comes from `.secrets/ewds.env` (same ECMWF account). The CDS needs its terms of use accepted on the account once. On 2026-12-17 a test request was refused for that reason, so the user has to accept them.
- `era5_bulk.py GRID RAW_DIR START END OUT`: same variables, units and signs as the HRRR files (see the script's docstring), so the cppdefs are unchanged.
  - Accumulated fields cover the hour ending at the valid time, like HRRR's 1 h APCP.
  - Land cells take the nearest sea cell, then fields are interpolated bilinearly to the model.

ERA5 is about 0.25° (~15 × 28 km here). Gap winds and barrier jets come out smoother than with HRRR's 3 km.
