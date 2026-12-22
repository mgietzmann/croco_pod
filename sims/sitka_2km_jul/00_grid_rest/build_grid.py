"""Build croco_grd.nc from grid.ini (copy of sims/gulf_2km/00_grid_rest/build_grid.py; the bathymetry file comes from grid.ini), using croco_pytools' own pieces.

Same steps as make_grid.py except the smoothing:
1. grid (create_grid); raw depth hraw: weighted average of the grid.ini topo_file over each cell
   with radius interp_rad (compute_hraw, as in GetTopo.topo), land capped at LAND_CAP first;
2. land mask from the bathymetry (GetMask.mask, hmin <= 0 branch: land where hraw <= hmin), then
   keep only water connected to the main water body (single_connect);
3. smoothing: lsmooth works on log(h / hmin) and needs h > 0. With hmin < 0 it lifts the mudflats
   to ~+0.15 m (tested), so it is run on h + SHIFT and SHIFT is taken off again;
4. save with croco_pytools' writer.

Usage: python build_grid.py [grid.ini]  -> croco_grd.nc
"""

import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.join(os.environ["PYTOOLS_DIR"], "prepro"))
from Modules import readers, toolsf
from Modules.config_tools import load_ini
from Modules.grid_tools import GetMask, create_grid
from Modules.input_class import InputData

HERE = Path(__file__).resolve().parent
READERS = os.path.join(os.environ["PYTOOLS_DIR"], "prepro", "readers.jsonc")
SHIFT = 10.0  # m added before log-smoothing so every depth is positive (hmin + SHIFT > 0)
# Land higher than this (m above MSL) is cut to it before averaging, so mountains don't fill in
# narrow arms and fjords: only where the coast is matters, not how high the land is. With
# hmin = -5 m (land = averaged elevation >= 5 m), a cap of 20 m puts the coastline roughly where a
# cell is half land (0.5 * 20 - 0.5 * ~10 m water = 5 m). Mudflats (<= ~5 m) are not affected.
LAND_CAP = 20.0


def raw_depth(grid, topo_file: str, reader: str, radius: float) -> np.ndarray:
    """Depth (m, positive down) averaged onto the grid: the hraw part of GetTopo.topo."""
    topo_type = readers.lookvar("Topo", reader, READERS)
    data = InputData(input_file=topo_file, dico=topo_type)
    data.select_area(grid, radius=radius)
    lon = data.ds[topo_type["lon"]].values
    lat = data.ds[topo_type["lat"]].values
    sign = -1 if topo_type["zaxis"] == "down" else 1
    topo = sign * data.ds[topo_type["topo"]].values.astype(np.float64)
    if np.isnan(topo).any():
        raise SystemExit("NaN in the topography input")
    topo = np.minimum(topo, LAND_CAP)  # elevation, positive up
    return toolsf.compute_hraw(lon, lat, topo.T, grid.lon, grid.lat, grid.pm, grid.pn, radius)


def main_water_body(grid, cfg) -> list:
    """[True, i, j] of the rho point nearest to the configured lon/lat (must be water)."""
    d = (grid.lon - cfg["main_water_body_lon"]) ** 2 + (grid.lat - cfg["main_water_body_lat"]) ** 2
    j, i = np.unravel_index(np.argmin(d), d.shape)
    if grid.hraw[j, i] <= 0:
        raise SystemExit(f"main water body point ({i}, {j}) is not water: h = {grid.hraw[j, i]}")
    return [cfg["mask_isolated_waterbodies"], int(i), int(j)]


def main() -> None:
    os.chdir(HERE)  # paths in grid.ini are relative to this folder
    config = load_ini(sys.argv[1] if len(sys.argv) > 1 else "grid.ini")
    smth = config["Grid_Smoothing_Params"]
    files = config["Grid_Input_Files"]
    hmin, hmax = smth["hmin"], smth["hmax"]
    if hmin + SHIFT <= 0:
        raise SystemExit(f"SHIFT {SHIFT} too small for hmin {hmin}")

    grid = create_grid(config)
    print(f"grid: {grid.lon.shape[1] - 2} x {grid.lon.shape[0] - 2} interior rho points")
    grid.hraw = raw_depth(grid, files["topo_file"], files["topo_file_reader"], smth["interp_rad"])

    sgl = main_water_body(grid, config["Grid_Isolated_Waterbodies"])
    GetMask.mask(GetMask, grid, files["shp_file"], hmin=hmin, sgl_connect=sgl)

    smoothing = getattr(toolsf, smth["smooth_meth"])
    h = smoothing(grid.hraw + SHIFT, hmin + SHIFT, hmax + SHIFT, smth["rfact"], grid.maskr)
    grid.h = np.asarray(h) - SHIFT

    grid.save_grid_nc(config)
    wet = grid.maskr > 0.5
    print(
        f"wet {wet.sum()} of {wet.size} rho points; h on water {grid.h[wet].min():.2f} to "
        f"{grid.h[wet].max():.1f} m; water cells above MSL (h < 0): {(grid.h[wet] < 0).sum()}"
    )
    print(f"wrote {HERE / (config['Croco_Files']['croco_grd_prefix'] + '.nc')}")


if __name__ == "__main__":
    main()
