"""Shared settings for the Alaska Peninsula bathymetry (sims/peninsula_2km_sep): model box, target grid, source files.
Copy of data/bathymetry/gulf_of_alaska/sources.py: new box, ETOPO tiles and seam zooms, Cook Inlet dropped
(outside the box), Zimmermann Aleutian Islands 100 m grid added.

Used by fetch.py (download + unzip) and stitch.py (merge into one lon/lat grid).
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
FIGURES = HERE / "figures"
OUTPUT = HERE / "bathy.nc"

# Model box (degrees): plain lon/lat, no rotation. User's box 165.1-151.8W, 53.0-58.5N, with the
# west edge moved to 166.0W (user, 2026-12-13) so Unimak Pass (~164.8W) is clear of the boundary.
# The stitched grid adds MARGIN on every side, so the grid builder's averaging has data past the edges.
MODEL_BOX = {"west": -166.0, "east": -151.8, "south": 53.0, "north": 58.5}
MARGIN = 0.2
GRID_BOX = {
    "west": MODEL_BOX["west"] - MARGIN,
    "east": MODEL_BOX["east"] + MARGIN,
    "south": MODEL_BOX["south"] - MARGIN,
    "north": MODEL_BOX["north"] + MARGIN,
}
# 1.5" in latitude (46.3 m) x 3" in longitude (48.4 m at 58.5 N): near-square ~48 m cells,
# kept from the gulf grid (finest source here is 100 m). 17520 x 14160 cells, ~1.0 GB per float32 field.
DLAT = 1.5 / 3600.0
DLON = 3.0 / 3600.0

# Seams: a higher-priority source is never changed; the layer below it is bent to meet it.
# The mismatch at the seam is split into a smooth part (Gaussian, SEAM_SMOOTH_M), faded out
# over SEAM_FADE_M, and the small-scale rest, faded out over SEAM_SHORT_M.
SEAM_FADE_M = 15_000.0
SEAM_SMOOTH_M = 2_000.0
SEAM_SHORT_M = 1_000.0

# Zoomed hillshade figures of seams: name -> (west, east, south, north).
SEAM_ZOOMS = {
    "unimak_pass": (-166.2, -163.2, 53.8, 55.2),
    "chignik": (-159.8, -157.4, 55.6, 56.8),
    "wgoa_ai_seam": (-162.0, -159.0, 54.2, 56.2),
}

WAYBACK = "https://web.archive.org/web/{stamp}id_/{url}"

# Downloads. sha1_b32: SHA-1 (base32) the Wayback Machine reports for that capture.
DOWNLOADS = {
    "ai": {
        # Zimmermann, Prescott & Rooper 2013 (NOAA TM AFSC-250), InPort 22164: Aleutian Islands
        # 100 m grid, 169E-161W per its record (east end Unimak). AFSC link is dead (redirect).
        "url": WAYBACK.format(
            stamp="20161212133611",
            url="http://www.afsc.noaa.gov/RACE/groundfish/bathymetry/AI_bathy.zip",
        ),
        "file": "AI_bathy.zip",
        "sha1_b32": "PAE55I5P7RZ2AI34QQWWS5AJYG5JWCLT",
    },
    "cgoa": {
        "url": WAYBACK.format(
            stamp="20150107043209",
            url="http://www.afsc.noaa.gov/RACE/groundfish/Bathymetry/CGOA_bathymetry_grid.zip",
        ),
        "file": "CGOA_bathymetry_grid.zip",
        "sha1_b32": "2OE5R2ETZD2564EXIE3RYGDPBQ2MZNVB",
    },
    "wgoa": {
        # Supplement of Zimmermann et al. 2019, Geosciences 9(10):409. Only the inner
        # WGOA_bathy_geotiff.zip is unpacked.
        "url": "https://www.mdpi.com/2076-3263/9/10/409/s1",
        "file": "geosciences-09-00409-s001.zip",
        "inner": "WGOA_bathy_geotiff.zip",
    },
}
ETOPO_URL = (
    "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/15s/"
    "15s_surface_elev_gtif/ETOPO_2022_v1_15s_{tile}_surface.tif"
)
# Source-ID tiles: for every ETOPO cell, the ID of the dataset its value came from.
ETOPO_SID_URL = (
    "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/15s/"
    "15s_surface_sid_gtif/ETOPO_2022_v1_15s_{tile}_surface_sid.tif"
)
# 15 x 15 deg tiles named by their north-west corner: these two cover GRID_BOX (166.2-151.6W, 52.8-58.7N).
ETOPO_TILES = ["N60W180", "N60W165"]

# NOAA CO-OPS tidal datums (National Tidal Datum Epoch values per station), used to move the
# Zimmermann grids from MLLW to MSL. The station list is every station with datums in GRID_BOX.
COOPS_STATIONS_URL = (
    "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=datums"
)
COOPS_DATUMS_URL = (
    "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/{id}/datums.json?units=metric"
)

# Merge order, lowest priority first. Each later source overwrites the ones before it
# where it has data (blended over FEATHER_M at its edges).
# depth_positive_down: True = file stores depth (m, down); False = elevation (m, up).
# zero_is_land: the CGOA and Cook Inlet grids store land as -0.0 instead of nodata (14.5 M
# and 19.6 M cells; real intertidal values are clearly non-zero), so |value| < 1e-6 is dropped.
# datum "MLLW": depths below mean lower low water; stitch.py moves them to mean sea level with
# the MSL - MLLW field from tides.py. Cook Inlet and WGOA state MLLW; CGOA doesn't (assumed).
LAYERS = [
    {"name": "etopo", "label": "ETOPO 2022 15s", "depth_positive_down": False},
    {
        "name": "cgoa",
        "label": "Zimmermann CGOA 100 m",
        "depth_positive_down": True,
        "zero_is_land": True,
        "datum": "MLLW",
    },
    {
        # Aleutian Islands, below WGOA (WGOA is newer, 2019, and overlaps it at 161-160W).
        # ESRI grid in EPSG:3338, depth positive down, land = nodata. Its metadata states no vertical datum;
        # MLLW assumed like the other Zimmermann grids (NOS soundings). Its TIN also runs across islands
        # (Akutan, Akun, Tigalda, Ugamak, Unalaska get depths of 1-5 m instead of land), so its cells are
        # dropped wherever the layers below it (ETOPO) are land higher than 5 m (the grid's land threshold).
        "name": "ai",
        "label": "Zimmermann Aleutian Islands 100 m",
        "depth_positive_down": True,
        "zero_is_land": True,
        "datum": "MLLW",
        "drop_over_land_m": 5.0,
    },
    {
        "name": "wgoa",
        "label": "Zimmermann WGOA 100 m",
        "depth_positive_down": True,
        "datum": "MLLW",
    },

    # Measured beats interpolated: where ETOPO's value comes from GMRT multibeam (source ID 5,
    # ETOPO 2022 User Guide v1.2 p. 6) it goes on top of the Zimmermann grids.
    {
        "name": "gmrt",
        "label": "ETOPO cells from GMRT multibeam",
        "depth_positive_down": False,
        "etopo_sid": 5,
    },
]
