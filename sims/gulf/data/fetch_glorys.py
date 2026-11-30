"""Download one GLORYS12 monthly mean (potential temperature, salinity) over the grid box.

GLORYS12V1, product GLOBAL_MULTIYEAR_PHY_001_030, dataset cmems_mod_glo_phy_my_0.083deg_P1M-m
(1/12 deg, 50 z-levels, 0.5-5728 m; checked 2026-11-30: 1993-01 to 2026-09). Needs a Copernicus
Marine login: croco-copernicus-login (alligator/design/copernicus_login.md).

Usage: python fetch_glorys.py 2022-08  -> raw/glorys/glorys12_monthly_2022-08.nc (rerun-safe)
"""

import sys

import copernicusmarine

from sources import GRID_BOX, RAW

DATASET = "cmems_mod_glo_phy_my_0.083deg_P1M-m"
VARIABLES = ["thetao", "so"]


def fetch(month: str):
    out_dir = RAW / "glorys"
    name = f"glorys12_monthly_{month}.nc"
    if (out_dir / name).exists():
        print(f"exists: {out_dir / name}")
        return out_dir / name
    out_dir.mkdir(parents=True, exist_ok=True)
    copernicusmarine.subset(
        dataset_id=DATASET,
        variables=VARIABLES,
        minimum_longitude=GRID_BOX["west"],
        maximum_longitude=GRID_BOX["east"],
        minimum_latitude=GRID_BOX["south"],
        maximum_latitude=GRID_BOX["north"],
        minimum_depth=0.0,
        maximum_depth=6000.0,
        start_datetime=f"{month}-01T00:00:00",
        end_datetime=f"{month}-01T00:00:00",
        output_directory=out_dir,
        output_filename=name,
    )
    print(f"wrote {out_dir / name}")
    return out_dir / name


if __name__ == "__main__":
    fetch(sys.argv[1] if len(sys.argv) > 1 else "2022-08")
