"""Download hourly ERA5 single-level fields over a box, one file per month, from the Copernicus
Climate Data Store (cdsapi). Used where HRRR-Alaska has no data: before its 2018 archive (Unalaska,
Dec 2017) or outside its domain, south of about 52N (Sitka / Wales, 2022). User OK for ERA5: 2026-12-17.

Writes raw/<name>/era5_{instant,accum}_<YYYY-MM>_<days>.nc and raw/<name>/era5_lsm.nc
(land-sea mask, one time). The CDS token is read from CDSAPI_KEY (.secrets/ewds.env, same ECMWF account).

Usage: python era5_fetch.py NAME WEST SOUTH EAST NORTH FIRST_DAY LAST_DAY
  e.g. python era5_fetch.py unalaska -171.0 52.5 -158.0 59.0 2017-11-30 2018-01-01
"""

import datetime
import os
import sys
from pathlib import Path

import cdsapi

URL = "https://cds.climate.copernicus.eu/api"
DATASET = "reanalysis-era5-single-levels"
# Two requests per month: the CDS cannot put instantaneous and accumulated fields in one plain NetCDF.
GROUPS = {
    "instant": [
        "2m_temperature",
        "2m_dewpoint_temperature",
        "10m_u_component_of_wind",
        "10m_v_component_of_wind",
        "mean_sea_level_pressure",
    ],
    "accum": [  # J m-2 or m, accumulated over the hour ending at the valid time
        "surface_net_solar_radiation",
        "surface_thermal_radiation_downwards",
        "surface_net_thermal_radiation",  # positive down
        "total_precipitation",
    ],
}
RAW = Path(__file__).resolve().parent / "raw"


def months(first: datetime.date, last: datetime.date):
    """(year, month, [days]) for every month the period touches."""
    d = first
    out = {}
    while d <= last:
        out.setdefault((d.year, d.month), []).append(f"{d.day:02d}")
        d += datetime.timedelta(days=1)
    return [(y, m, days) for (y, m), days in sorted(out.items())]


def main() -> None:
    name, w, s, e, n, first, last = sys.argv[1:8]
    area = [float(n), float(w), float(s), float(e)]  # CDS order: N, W, S, E
    first = datetime.date.fromisoformat(first)
    last = datetime.date.fromisoformat(last)
    out = RAW / name
    out.mkdir(parents=True, exist_ok=True)
    client = cdsapi.Client(url=URL, key=os.environ["CDSAPI_KEY"])
    hours = [f"{h:02d}:00" for h in range(24)]
    lsm = out / "era5_lsm.nc"
    if not lsm.exists():
        client.retrieve(DATASET, {
            "product_type": ["reanalysis"], "variable": ["land_sea_mask"],
            "year": [str(first.year)], "month": [f"{first.month:02d}"], "day": [f"{first.day:02d}"],
            "time": ["00:00"], "area": area, "data_format": "netcdf", "download_format": "unarchived",
        }, str(lsm))  # fmt: skip
        print(f"wrote {lsm}")
    for y, m, days in months(first, last):
        for group, variables in GROUPS.items():
            path = out / f"era5_{group}_{y}-{m:02d}_{days[0]}-{days[-1]}.nc"
            if path.exists():
                print(f"exists: {path}")
                continue
            client.retrieve(DATASET, {
                "product_type": ["reanalysis"], "variable": variables,
                "year": [str(y)], "month": [f"{m:02d}"], "day": days, "time": hours,
                "area": area, "data_format": "netcdf", "download_format": "unarchived",
            }, str(path))  # fmt: skip
            print(f"wrote {path}")

if __name__ == "__main__":
    main()
