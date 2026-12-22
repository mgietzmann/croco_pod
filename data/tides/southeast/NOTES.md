# Southeast Alaska / northern BC tide data

FES tide harmonics cropped to the sims/sitka_2km_jul grid, shared with sims/wales_2km_jun (139.0-128.5W, 50.0-59.0N) plus a 1° margin, built 2026-12-17 from the cached global files (no download):

```sh
croco-aviso-tides --grid sims/sitka_2km_jul/00_grid_rest/croco_grd.nc data/tides/southeast.new
```

The tool wants a new folder, so the output went to `southeast.new` and was then moved here. Sources and choices are the same as in `../gulf_of_alaska/NOTES.md`: FES2022b heights and FES2014a currents, waves M2 S2 N2 K2 K1 O1 P1 Q1. Git tracks only the `.md` files.
