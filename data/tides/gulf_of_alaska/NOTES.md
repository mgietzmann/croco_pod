# Gulf of Alaska tide data

FES tide harmonics cropped to the gulf model grid plus a 1° margin: 157.03–142.97W, 52.98–62.72N.
Used by every gulf tide step (first: `sims/gulf/01_tides/`). Remote files and checksums: `SOURCES.md`.

- Heights `fes2022b_h/`: FES2022b `ocean_tide_extrapolated` (1/30°, extrapolated to the coast).
- Currents `fes2014a_u/`, `fes2014a_v/`: FES2014a (1/16°); missing (fill) at coastal cells,
  33 % of the crop. croco_pytools fills them when it builds the forcing file.
- Waves M2 S2 N2 K2 K1 O1 P1 Q1. Units cm and cm/s, as in the source (pytools converts by the
  `units` attribute). `lon` in the grid's convention (−180–180).
- Chosen with the user on 2026-12-01 (option A: FES2022b heights + FES2014a currents).

Rebuild (global files come from `.cache/aviso/`, downloaded only if missing; the output folder must be new):

```sh
croco-aviso-tides --grid sims/gulf/00_grid_rest/croco_grd.nc data/tides/gulf_of_alaska.new
```

The global files are ~5.7 GB (4.4 GB of them currents); AVISO allows 1–2 connections, never
download in parallel. A rebuild from the cache took 2 min 19 s (`logs/`). Git tracks only the `.md` files.
Moved here from `sims/gulf/data/fes_tides/` on 2026-12-02; the logs still show the old path.
