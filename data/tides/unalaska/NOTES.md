# Unalaska tide data

FES tide harmonics cropped to the sims/unalaska_2km_dec grid (171.0-158.5W, 52.5-58.5N) plus a 1° margin, built 2026-12-17 from the cached global files (no download):

```sh
croco-aviso-tides --grid sims/unalaska_2km_dec/00_grid_rest/croco_grd.nc data/tides/unalaska.new
```

The tool wants a new folder, so the output went to `unalaska.new` and was then moved here. Sources and choices are the same as in `../gulf_of_alaska/NOTES.md`: FES2022b heights and FES2014a currents, waves M2 S2 N2 K2 K1 O1 P1 Q1. Git tracks only the `.md` files.
