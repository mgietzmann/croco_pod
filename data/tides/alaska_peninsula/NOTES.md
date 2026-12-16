# Alaska Peninsula tide data

FES tide harmonics cropped to the sims/peninsula_2km_sep grid (166.0-151.8W, 53.0-58.5N) plus a 1° margin, built 2026-12-13 from the cached global files (no download):

```sh
croco-aviso-tides --grid sims/peninsula_2km_sep/00_grid_rest/croco_grd.nc data/tides/alaska_peninsula.new
```

The output was written to `alaska_peninsula.new` and moved here, because the tool wants a new folder. Same sources and choices as `../gulf_of_alaska/NOTES.md`: FES2022b heights and FES2014a currents, waves M2 S2 N2 K2 K1 O1 P1 Q1. Git tracks only the `.md` files.
