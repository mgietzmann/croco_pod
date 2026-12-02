# 03 atmosphere

Fourth step of the gulf model: surface wind, heating and freshwater from NOAA HRRR-Alaska (3 km)
through CROCO's bulk formulas, on top of 02b (GLORYS currents + FES tides). Agreed with the user
2026-12-02.

## Setup

- Bulk file: `hrrr_ak_bulk_2022-07-31T21_2022-09-01T00.nc` (here; per grid) from `croco-hrrr-ak`
  (`alligator/design/hrrr_ak.md`); source notes in `data/atmosphere/gulf_of_alaska/NOTES.md`.
- Initial/boundary: 02's GLORYS files (`../02_currents/croco_{ini,bry}_mercator_*.nc`); tides:
  `../01_tides/croco_tide_fes2022.nc`; grid: `croco_grd.nc` (symlink).

## Decisions (user, 2026-12-02)

1. Base = 02b (currents + tides): both layers validated; the atmosphere is the one change.
2. `BULK_LW` on (stock: off): downward longwave from HRRR, upward computed from the model's own SST,
   so the longwave stays consistent as the model SST departs from HRRR's.
3. `READ_PATM` + `OBC_PATM` on (stock): air pressure in the model (inverse barometer, ~1 cm/hPa), so
   sea level can be compared with observed (not only predicted) gauge levels. Not known: whether
   GLORYS's edge sea level already includes it; watch the edges.
4. 2-day test, then 10 days (2022-08-01 → 08-11): enough to see it doesn't collapse; long runs
   overnight (user, 2026-12-02, changed from a month).

03a config = 02b with (marked `gulf 03a` in cppdefs.h): `BULK_FLUX` on, `ONLINE` off (file on the
model grid), `BULK_LW` on, `ANA_SMFLUX`, `ANA_SRFLUX`, `ANA_SSFLUX` off (`ANA_SMFLUX` is still called
under `BULK_FLUX`, `get_vbc.F` 234, so it would override the wind stress); stock `GUSTINESS`,
`READ_PATM`, `OBC_PATM`. croco.in: `bulk_forcing`; daily averages also hold wind stress and surface
fluxes (auxiliary flags 15–23 in `read_inp.F`'s order: Wstr UWstr VWstr Shflx Swflx rsw rlw lat sen).

## Outputs

Headline: does the atmosphere fix the surface drift, and do currents and tides survive?
1. Surface T and S vs GLORYS per day (rms), next to 02a's drift (02a: ~1.0 °C, ~0.7 after a month).
2. Model SST vs measured water temperature at the NOAA buoys (NDBC `WTMP`), with 02a's for comparison.
3. Movie: SST and surface currents with wind arrows, hourly.
4. Daily-mean surface heat flux maps (net, shortwave, longwave, latent, sensible) and wind stress.
5. Tide checks (sea level vs FES, arrows movie), 02's currents checks (maps, transports), NOAA gauges
   vs observed sea level with the mean removed.

Diagnostics as before (Courant, KE, edges, 25 h mean sea level).

## Results

- Smoke test (5 h, 7-hour HRRR test file): `MAIN: DONE`; caught a broken grid symlink (fixed).
- 2-day test (`03a_atmosphere/test2d/`, 2 ranks): `MAIN: DONE`, 920 s.
- Rank bench (100 steps): 2 ranks 65.9 s, 4 ranks 39.4 s, 6 ranks 32.9 s, identical KE; 03a now 6 ranks.

### 03a, 10 days (2022-08-01 → 08-11, 6 ranks): `MAIN: DONE`, 2263 s, 0.314 s/step

1. Surface drift vs GLORYS on day 10: rms T 0.47 °C (02a 0.62), S 0.630 (02a 0.625); 200 m: T 0.16,
   S 0.038 (02a 0.15, 0.037).
2. SST − buoy water temperature, mean / rms (°C), 03a | 02a: 46001 −0.60/0.60 | −0.86/0.89;
   46078 −0.01/0.13 | −0.25/0.41; 46077 Shelikof +0.62/0.76 | +1.00/1.05; 46076 +0.15/0.48 | +0.11/0.41;
   46061 −0.30/0.55 | +0.04/0.44; 46060 −0.02/0.39 | +0.15/0.67. Better at 4 of 6 buoys.
3. `atmos_movie.mp4`.
4. Surface fluxes, 10-day mean over wet cells (W/m², + into the ocean): net +83 (2–98 %: +38 to +118),
   shortwave +134, longwave −26, latent −23, sensible −1; wind stress mean 0.093 N/m², max 0.163.
   (The avg file has no net heat flux despite the flag; net = sum of the four.)
5. Tides vs FES on the open coast: std ratio 0.98–1.03, lag 0, corr 0.997–0.998 (as 02b). Slope
   transports as 02b (148W stronger than GLORYS, as before). 25 h mean sea level −0.134 → −0.031 m
   (air pressure: the model now has the inverse barometer).
- Diagnostics: max vertical Courant 30.7 on the upper Cook Inlet flats (h −3.4 m; 02b 5.5), > 1 in 20 of
  241 h; stable (`VADV_ADAPT_IMP`). Max vertical Courant from `omega` in the analysis of 02's script
  (wet cells) 1.31. Edge bands max |ubar| W 1.43, E 0.62, S 0.22 m/s.
