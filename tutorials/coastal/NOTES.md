# COASTAL test case (Vilaine / Loire, realistic)

Seeded with `croco-seed tutorials/coastal --croco-in Coastal`; in `cppdefs.h` only `#define COASTAL` /
`#undef REGIONAL` changed (COASTAL defines VILAINE; param.h 180 x 130 x 10).

Inputs from https://data-croco.ifremer.fr/CONFIGS_EXAMPLES/Run_VILAINE.tar.gz (dated 2023-02/2022-03),
copied in by hand (not in git): croco_grd.nc, croco_frc_vilaine.nc (15 tidal constituents),
bry_vilaine_20150101.nc (west/south; zeta, ubar, vbar all 0, only T/S), vilaine_ini.nc,
croco_runoff_vilaine.nc (Loire, Vilaine at Arzal, 2015), met_vilaine_20150101.nc (AROME),
wave_vilaine_20150101.nc, sed_init.nc (read by the MUSTANG namelist).

`croco.in`: three file names changed to match the download (boundary, wave_offline, online path; with AROME
the online line is the file name itself, online_bulk_var.F:104). Otherwise stock: dt 40 s, NDTFAST 10,
2015-01-01 00:00 to 12:00 (12 h, 1080 steps), hourly history.

## Agreed outputs (2026-11-29)

1. Movie of sea level (map view), dry cells shown.
2. Movie of surface S with depth-averaged current arrows.

## Results

Run 2026-11-29, serial: `MAIN: DONE`, 1594 s wall (~1.5 s/step), no blow-up; 13 hourly records.
Grid: ~800 m (dx 785-799 m, dy 802 m), ~143 x 104 km, 10 uniform sigma levels, depth -2.5 to 114 m.
Dry cells are written as -999 (`ZETA_DRY_IO`, `FILLVAL`). Movies (`python plot_coastal.py`):
`coastal_zeta.mp4`, `coastal_surf_salt.mp4` (arrows rotated to east/north with `angle`).
