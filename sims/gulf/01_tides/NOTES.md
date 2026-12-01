# 01 tides

Second step of the gulf model: tides at the open boundaries (and the tidal potential), on top of
the 00b setup (stratified, at rest). Grid: `../00_grid_rest/croco_grd.nc` (symlinked here, because
pytools reads the grid from the folder it writes to).

## Tide forcing file (2026-12-01)

- Data: `../data/fes_tides/` from `croco-aviso-tides --grid ../00_grid_rest/croco_grd.nc` (grid + 1°):
  FES2022b heights (`ocean_tide_extrapolated`, 1/30°) + FES2014a currents (1/16°), 8 waves
  M2 S2 N2 K2 K1 O1 P1 Q1. Remote files and checksums in `../data/fes_tides/SOURCES.md`.
- `tides.ini` → `croco_tide_fes2022.nc` (19.5 MB) with croco_pytools `make_tides.py`:
  currents on, tidal potential on (COASTAL defines POT_TIDES), nodal corrections for 2022-08-01,
  phases referenced to the model clock origin 1900-01-01 (00b's initial file is days since then).
- Run it from `$PYTOOLS_DIR/prepro`: it reads `./Modules/tides.txt` relative to the working
  directory. `cd $PYTOOLS_DIR/prepro && python make_tides.py <abs path>/tides.ini`.
- **`make_tides.py` exits 0 on errors** (bare `sys.exit()`): check the log for `ERROR` and that the
  file exists. First try failed that way: the cropped FES files were in 0–360 longitudes, and pytools
  only wraps longitudes for global data (`tides_tools.py` 638–672). Fixed in `croco-aviso-tides`
  (lon now written in the grid's convention).
- FES2014a currents are fill (no data) at coastal cells (33 % of the cropped grid). pytools filled
  them: no wet cell has a NaN or fill value in any wave (how it fills was not looked up).

M2 in the file (wet cells; Cmax = semi-major axis of the current ellipse):

| | wet cells | M2 amplitude | M2 Cmax | Cmax on shelf < 200 m |
|---|---|---|---|---|
| west edge, 156W | 100 | 0.69–1.33 m | 0.035–0.40 m/s | 0.09–0.40 m/s |
| east edge, 144W | 168 | 0.86–1.03 m | 0.006–0.065 m/s | 0.027–0.065 m/s |
| south edge, 54N | 176 | 0.69–0.86 m | 0.019–0.036 m/s | — |
| whole domain | | up to 3.76 m (upper Cook Inlet) | up to 2.49 m/s | |

Tidal potential amplitude (M2): 3.7–5.7 cm. Not yet compared with NOAA station constants.

## Run (to agree before it runs)

Config, run length and the outputs to measure are still to be decided.
