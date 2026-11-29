# ESTUARY test case (3D tidal estuary)

Seeded with `croco-seed tutorials/estuary --croco-in Estuary`; in `cppdefs.h` only `#define ESTUARY` /
`#undef REGIONAL` changed. Stock case.

## Setup (from /opt/croco v2.1.3)

- Grid 200 x 90 x 5, 120 km x 9 km (dx 600 m, dy 100 m), f = 0. `NEW_S_COORD`, theta_s = theta_b = 0.
- Bathymetry (`ana_grid.F:1000`): funnel estuary, mouth at i = 40 (24 km); depth 20 m offshore, 10 m at
  the mouth, 2.5 m upstream; width narrows exponentially upstream; intertidal banks with `WET_DRY`.
- Tide: open west edge, zeta = 2 sin(2 pi t / 12 h) (2 m amplitude, 12 h); `ESTUARY_TIDE` (second wave) off.
- River: PSOURCE at (200, 45), Qbar -400 m3/s (westward), T 10, S 0, sand 0.05 (MUSTANG `key_sand2D`).
- Initial: T 10; S linear 35.5 offshore -> 0 at the river end.
- Linear EOS with TCOEF = SCOEF = 0 (`lin_EOS_cff: 30. 20. 35.5 0.0 0.0`, no NONLIN_EOS): density is
  uniform, S and T are passive.
- GLS mixing, WENO5 advection, sponge 1 km, UV_VIS2 1.27 m2/s, no tracer diffusion.
- Run: start_date/end_date in croco.in override NTIMES: 17280 x 5 s = 24 h (two tides); history every
  hour (output_time_steps DT_HIS = 1 h overrides NWRT 100), 25 records.

## Agreed outputs (2026-11-29)

1. Movie of zeta (map view), dry cells shown.
2. Movie of surface S with depth-averaged current arrows.
3. Movie of the along-estuary x-z section of S and u along the centre line (j = 45).

## Results

Needs `TEST_CASES/estuary_dredging_settings.txt` and `TEST_CASES/estuary_dredging_areas.nc` (MUSTANG
dredging), copied by hand from /opt/croco/TEST_CASES (first try stopped: `Error opening dredging_settings_file`).
Run 2026-11-29: `MAIN: DONE`, 1566 s wall, no blow-up. Movies (`python plot_estuary.py`):
`estuary_zeta.mp4`, `estuary_surf_salt.mp4`, `estuary_section.mp4`.
