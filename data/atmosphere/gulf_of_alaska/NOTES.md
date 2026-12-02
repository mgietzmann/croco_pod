# Gulf of Alaska atmosphere

Surface atmosphere for gulf model bulk forcing (wind, heating, freshwater).

- Source: NOAA HRRR-Alaska, 3 km, hourly forcing from the 3-hourly runs' f01–f03 (user, 2026-12-02:
  chosen over ERA5 for the coastal gap winds and barrier jets). Raw fields are cached in
  `<workspace>/.cache/hrrr_ak/` (whole HRRR-AK domain, ~8 MB per hour); built with
  `croco-hrrr-ak` (`alligator/design/hrrr_ak.md`).
- Bulk files are per grid and live in the sim step that uses them (e.g. `sims/gulf/03_atmosphere/`).
- Checked 2026-12-02: all 264 runs 2022-07-31 → 09-01 have f01–f03; HRRR-AK covers the gulf grid + 1°
  with ≥ 53 cells to spare.
- `check_buoys.py BULK GRID`: winds vs NOAA NDBC buoys (46001, 46078, 46077, 46108, 46076, 46061,
  46060, 46081); buoy files cached in `raw/ndbc/`. Logs of builds in `logs/`. Git tracks `.md`, `.py`.

## August 2022 build (2026-12-02)

`croco-hrrr-ak` on the gulf grid, 2022-07-31T21 → 09-01T00 (748 hours): 27 min, 1.0 GB bulk file
(moved to `sims/gulf/03_atmosphere/`), raw cache 6.4 GB. Log: `logs/hrrr_ak_2022-08.log`.

Winds vs NDBC buoys (`check_buoys.py`, hours with both speeds > 3 m/s): mean direction difference
+3 to +15° (rms 13–41°), model/buoy speed 0.85–1.19 (10 m vs ~4 m), speed correlation 0.61–0.91;
best in open water (46001, 46078: 0.90–0.91), worst in Prince William Sound (46060, 46081). No sign
of a rotation error (that would be a 26–39° offset growing westward). 46108: no wind records in
August. Small clockwise offset not explained.
