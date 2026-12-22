"""Southeast copy of data/ocean/gulf_of_alaska/fetch_glorys.py (box only changed). Download GLORYS12 over the grid box: one monthly mean (T, S) or daily means (T, S, u, v, zeta).

GLORYS12V1, product GLOBAL_MULTIYEAR_PHY_001_030 (1/12 deg, 50 z-levels, 0.5-5728 m):
- monthly: dataset cmems_mod_glo_phy_my_0.083deg_P1M-m (checked 2026-11-30: 1993-01 to 2026-09);
- daily:   dataset cmems_mod_glo_phy_my_0.083deg_P1D-m (checked 2026-12-02: 1993-01-01 to 2026-10).
Needs a Copernicus Marine login: croco-copernicus-login (alligator/design/copernicus_login.md).

Usage:
  python fetch_glorys.py 2022-08                          -> raw/glorys/glorys12_monthly_2022-08.nc
  python fetch_glorys.py --daily 2022-07-31 2022-09-01    -> raw/glorys/glorys12_daily_2022-07-31_2022-09-01.nc
Rerun-safe: an existing file is not downloaded again.
"""

import sys
from pathlib import Path

import copernicusmarine

RAW = Path(__file__).resolve().parent / "raw"
MODEL_BOX = {
    "west": -139.0,
    "east": -128.5,
    "south": 50.0,
    "north": 59.0,
}  # 139.0-128.5W, 50.0-59.0N (sims/sitka_2km_jul and sims/wales_2km_jun)
# Margin around the model box, degrees. croco_pytools' make_ini/make_bry pad the grid by
# 6 x max(source, grid spacing) (~0.5 deg here) and leave the grid's outer ring NaN when the data
# stop closer than that; 1 deg is pytools' own download default (grd_extent_padding).
MARGIN = {"monthly": 0.2, "daily": 1.0}

PRODUCTS = {
    "monthly": ("cmems_mod_glo_phy_my_0.083deg_P1M-m", ["thetao", "so"]),
    "daily": (
        "cmems_mod_glo_phy_my_0.083deg_P1D-m",
        ["thetao", "so", "uo", "vo", "zos"],
    ),
}


def fetch(kind: str, start: str, end: str, name: str) -> Path:
    out = RAW / "glorys" / name
    if out.exists():
        print(f"exists: {out}")
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    dataset, variables = PRODUCTS[kind]
    pad = MARGIN[kind]
    copernicusmarine.subset(
        dataset_id=dataset,
        variables=variables,
        minimum_longitude=MODEL_BOX["west"] - pad,
        maximum_longitude=MODEL_BOX["east"] + pad,
        minimum_latitude=MODEL_BOX["south"] - pad,
        maximum_latitude=MODEL_BOX["north"] + pad,
        minimum_depth=0.0,
        maximum_depth=6000.0,
        start_datetime=f"{start}T00:00:00",
        end_datetime=f"{end}T00:00:00",
        output_directory=out.parent,
        output_filename=out.name,
    )
    print(f"wrote {out}")
    return out


def main() -> None:
    args = sys.argv[1:]
    if args[:1] == ["--daily"]:
        start, end = args[1], args[2]
        fetch("daily", start, end, f"glorys12_daily_{start}_{end}.nc")
    else:
        month = args[0] if args else "2022-08"
        fetch("monthly", f"{month}-01", f"{month}-01", f"glorys12_monthly_{month}.nc")


if __name__ == "__main__":
    main()
