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
