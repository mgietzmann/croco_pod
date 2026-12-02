"""Basin glacier fraction on the GloFAS v4 0.05° grid, from RGI 6.0 Alaska glacier outlines.

1. Rasterise the RGI 6.0 region 01 (Alaska) outlines at 0.005° (10 x 10 per GloFAS pixel) and
   average: fraction of each GloFAS pixel covered by glacier.
2. Accumulate glacier area and pixel area downstream along the GloFAS drainage map (ldd), pixels in
   order of increasing GloFAS upstream area; basin glacier fraction = upstream glacier area /
   upstream area.
3. Check: the accumulated pixel area must match GloFAS's own upstream-area map (printed for the
   largest river ends in the crop).

Crop 160-136W, 52-65N: wide enough to hold the whole Copper and Susitna basins.
Output: glacier_fraction_glofas.nc (git-ignored): glacier_frac (pixel), basin_glacier_frac,
upstream_area_km2 (accumulated), on the GloFAS lat/lon of the crop.
Usage: python glacier_fraction.py
"""

import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio.features
import xarray as xr
from rasterio.transform import from_origin

HERE = Path(__file__).resolve().parent
RGI = HERE / "raw" / "rgi" / "01_rgi60_Alaska.zip"
AUX = HERE / "raw" / "glofas_aux"
OUT = HERE / "glacier_fraction_glofas.nc"
CROP = (-160.0, -136.0, 52.0, 65.0)  # lon0, lon1, lat0, lat1
FINE = 10  # sub-pixels per GloFAS pixel side
R_EARTH = 6371.0  # km
STEP = {
    1: (1, -1),
    2: (1, 0),
    3: (1, 1),
    4: (0, -1),
    6: (0, 1),
    7: (-1, -1),
    8: (-1, 0),
    9: (-1, 1),
}


def glofas_crop(name, var):
    ds = xr.open_dataset(AUX / name)
    la = "lat" if "lat" in ds.dims else "latitude"
    lo = "lon" if "lon" in ds.dims else "longitude"
    da = ds[var].sel({la: slice(CROP[3], CROP[2]), lo: slice(CROP[0], CROP[1])})
    return da.values, da[la].values, da[lo].values


def pixel_glacier_fraction(lat, lon):
    """Fraction of each GloFAS pixel (rows north->south) covered by RGI glaciers."""
    with zipfile.ZipFile(RGI) as z:
        shp = next(n for n in z.namelist() if n.endswith(".shp"))
    g = gpd.read_file(f"zip://{RGI}!{shp}").to_crs("EPSG:4326")
    d = abs(lon[1] - lon[0])
    west, north = lon[0] - d / 2, lat[0] + d / 2
    shape = (len(lat) * FINE, len(lon) * FINE)
    fine = rasterio.features.rasterize(
        ((geom, 1) for geom in g.geometry), out_shape=shape,
        transform=from_origin(west, north, d / FINE, d / FINE), fill=0, dtype="uint8",
    )  # fmt: skip
    return fine.reshape(len(lat), FINE, len(lon), FINE).mean(axis=(1, 3))


def accumulate(ldd, up, values):
    """Sum `values` over each pixel's upstream basin, following ldd (pits and ocean stop)."""
    acc = np.where(np.isfinite(ldd), values, 0.0).astype(float)
    order = np.argsort(np.nan_to_num(up, nan=np.inf), axis=None)
    ny, nx = ldd.shape
    for flat in order:
        j, i = divmod(int(flat), nx)
        v = ldd[j, i]
        if not np.isfinite(v) or int(v) == 5:
            continue
        dj, di = STEP[int(v)]
        y, x = j + dj, i + di
        if 0 <= y < ny and 0 <= x < nx:
            acc[y, x] += acc[j, i]
    return acc


def main() -> None:
    ldd, lat, lon = glofas_crop("ldd_glofas_v4_0.nc", "ldd")
    up, _, _ = glofas_crop("uparea_glofas_v4_0.nc", "uparea")
    up_km2 = up / 1e6
    d = np.deg2rad(abs(lon[1] - lon[0]))
    area = (R_EARTH**2 * d * d * np.cos(np.deg2rad(lat)))[:, None] * np.ones(len(lon))
    frac = pixel_glacier_fraction(lat, lon)
    glac_acc = accumulate(ldd, up, frac * area)
    area_acc = accumulate(ldd, up, area)
    basin = np.where(area_acc > 0, glac_acc / area_acc, np.nan)
    pits = np.argwhere(ldd == 5)
    big = sorted(pits, key=lambda p: -np.nan_to_num(up_km2[p[0], p[1]]))[:8]
    print(
        "check at the 8 largest river ends: accumulated area / GloFAS upstream area, basin glacier fraction"
    )
    for j, i in big:
        print(f"  {lat[j]:.3f}N {lon[i]:.3f}  {area_acc[j, i]:9.0f} / {up_km2[j, i]:9.0f} km2"
              f" = {area_acc[j, i] / up_km2[j, i]:.3f}   glacier {100 * basin[j, i]:5.1f} %")  # fmt: skip
    xr.Dataset(
        {
            "glacier_frac": (("lat", "lon"), frac.astype("f4")),
            "basin_glacier_frac": (("lat", "lon"), basin.astype("f4")),
            "upstream_area_km2": (("lat", "lon"), area_acc.astype("f4")),
        },
        coords={"lat": lat, "lon": lon},
        attrs={
            "source": "RGI 6.0 region 01 (Alaska), GloFAS v4.0 ldd/uparea",
            "script": Path(__file__).name,
        },
    ).to_netcdf(OUT)
    print(f"wrote {OUT.name}; pixels with any glacier: {(frac > 0).sum()}, glacier area in crop "
          f"{(frac * area).sum():.0f} km2")  # fmt: skip


if __name__ == "__main__":
    main()
