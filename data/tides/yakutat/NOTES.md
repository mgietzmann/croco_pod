# Yakutat tide data

FES tide harmonics cropped to the sims/yakutat_2km_apr grid (147.0-135.5W, 56.5-60.5N) plus a 1° margin, built 2026-12-17 from the cached global files (no download):

```sh
croco-aviso-tides --grid sims/yakutat_2km_apr/00_grid_rest/croco_grd.nc data/tides/yakutat.new
```

The tool wants a new folder, so the output went to `yakutat.new` and was then moved here. Sources and choices are the same as in `../gulf_of_alaska/NOTES.md`: FES2022b heights and FES2014a currents, waves M2 S2 N2 K2 K1 O1 P1 Q1. Git tracks only the `.md` files.
