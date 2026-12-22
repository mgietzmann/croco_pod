"""ERA5 (era5_fetch.py files) -> CROCO bulk forcing file, in the same variables, units and sign
conventions as croco-hrrr-ak (alligator/hrrr_ak.py, design/hrrr_ak.md), so runs use the same cppdefs
(BULK_FLUX, BULK_LW, READ_PATM) and only the forcing source changes.

Per hour (valid time t; accumulated fields cover t-1h..t, as HRRR's 1 h APCP does):
  tair     = t2m - 273.15                                   C
  rhum     = e_s(d2m) / e_s(t2m)  (Tetens over water, ECMWF IFS constants)   fraction
  radsw    = ssr / 3600            net shortwave, positive down              W m-2
  radlw_in = strd / 3600           downward longwave                         W m-2
  radlw    = -str / 3600           net longwave, positive UP                 W m-2
  prate    = tp * 1000 * 2.4       m in 1 h -> cm/day (CROCO's unit)
  uwnd, vwnd = (u10, v10) rotated from east/north to the grid's xi/eta (grid angle)
  patm     = msl                                                             Pa
Land ERA5 cells (lsm >= 0.5) take the value of the nearest sea cell first (as croco-hrrr-ak does with
HRRR's land mask), then everything is interpolated bilinearly in lon/lat to the model rho points.

Usage: python era5_bulk.py GRID RAW_DIR START END OUT
  START, END: first and last hour, e.g. 2017-11-30T21 2018-01-01T00
"""

import datetime
import sys
from pathlib import Path

import netCDF4
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import distance_transform_edt

OUT_VARS = {  # same names, long names and units as alligator/hrrr_ak.py
    "tair": ("surface air temperature 2 m", "Celsius"),
    "rhum": ("surface air relative humidity 2 m", "fraction"),
    "radsw": ("net shortwave radiation, positive downward", "Watts meter-2"),
    "radlw": ("net longwave radiation, positive upward (CROCO without BULK_LW)", "Watts meter-2"),
    "radlw_in": ("downward longwave radiation (CROCO with BULK_LW)", "Watts meter-2"),
    "prate": ("precipitation rate", "centimeter day-1"),
    "uwnd": ("10 m wind along xi", "meter second-1"),
    "vwnd": ("10 m wind along eta", "meter second-1"),
    "patm": ("sea level pressure", "Pascal"),
}
ORIGIN = datetime.datetime(1900, 1, 1)


def e_sat(t_k):
    """Saturation vapour pressure over water [Pa], Tetens with ECMWF IFS constants."""
    return 611.21 * np.exp(17.502 * (t_k - 273.16) / (t_k - 32.19))


def read_group(raw: Path, group: str):
    """{valid time (datetime): {var: 2-D field}} and the (lat, lon) axes, from all files of a group."""
    fields, axes = {}, None
    for path in sorted(raw.glob(f"era5_{group}_*.nc")):
        with netCDF4.Dataset(path) as nc:
            nc.set_auto_mask(False)
            tv = "valid_time" if "valid_time" in nc.variables else "time"
            times = netCDF4.num2date(nc[tv][:], nc[tv].units, only_use_cftime_datetimes=False,
                                     only_use_python_datetimes=True)  # fmt: skip
            lat = np.asarray(nc["latitude"][:], float)
            lon = (np.asarray(nc["longitude"][:], float) + 180) % 360 - 180
            axes = (lat, lon) if axes is None else axes
            if not (np.allclose(axes[0], lat) and np.allclose(axes[1], lon)):
                raise ValueError(f"{path.name}: grid differs from the other files")
            names = [v for v in nc.variables if nc[v].ndim == 3]
            for k, t in enumerate(times):
                rec = fields.setdefault(t.replace(tzinfo=None), {})
                for v in names:
                    rec[v] = np.asarray(nc[v][k], float)
    return fields, axes


def main() -> None:
    grid, raw, start, end, out = sys.argv[1:6]
    raw, out = Path(raw), Path(out)
    t0 = datetime.datetime.strptime(start, "%Y-%m-%dT%H")
    t1 = datetime.datetime.strptime(end, "%Y-%m-%dT%H")
    hours = [t0 + datetime.timedelta(hours=k) for k in range(int((t1 - t0).total_seconds() // 3600) + 1)]

    with netCDF4.Dataset(grid) as g:
        g.set_auto_mask(False)
        mlon = (np.asarray(g["lon_rho"][:], float) + 180) % 360 - 180
        mlat = np.asarray(g["lat_rho"][:], float)
        angle = np.asarray(g["angle"][:], float) if "angle" in g.variables else np.zeros_like(mlon)

    inst, axes = read_group(raw, "instant")
    acc, axes2 = read_group(raw, "accum")
    if not (np.allclose(axes[0], axes2[0]) and np.allclose(axes[1], axes2[1])):
        raise ValueError("instant and accum files are on different grids")
    lat, lon = axes
    with netCDF4.Dataset(raw / "era5_lsm.nc") as nc:
        nc.set_auto_mask(False)
        lsm = np.asarray(nc["lsm"][0], float)
    if lsm.shape != (len(lat), len(lon)):
        raise ValueError("land-sea mask grid differs from the data")
    if not (lon.min() <= mlon.min() and mlon.max() <= lon.max() and lat.min() <= mlat.min() and mlat.max() <= lat.max()):
        raise ValueError("model grid is not inside the ERA5 box")
    # nearest sea cell for every land cell
    _, (jj, ii) = distance_transform_edt(lsm >= 0.5, return_indices=True)
    order = np.argsort(lat)  # RegularGridInterpolator wants increasing axes
    pts = np.column_stack([mlat.ravel(), mlon.ravel()])

    def to_model(f):
        f = f[jj, ii][order]
        return RegularGridInterpolator((lat[order], lon), f)(pts).reshape(mlon.shape)

    missing = [t for t in hours if t not in inst or t not in acc]
    if missing:
        raise ValueError(f"{len(missing)} hours missing in the ERA5 files, first {missing[0]}")

    nc = netCDF4.Dataset(out, "w")
    nc.createDimension("eta_rho", mlon.shape[0])
    nc.createDimension("xi_rho", mlon.shape[1])
    nc.createDimension("bulk_time", None)
    tv = nc.createVariable("bulk_time", "f8", ("bulk_time",))
    tv.long_name, tv.units = "time", "days since 1900-01-01 00:00:00"
    for name, (long_name, units) in OUT_VARS.items():
        v = nc.createVariable(name, "f4", ("bulk_time", "eta_rho", "xi_rho"))
        v.long_name, v.units = long_name, units
    nc.title = "CROCO bulk forcing from ECMWF ERA5 (0.25 deg, hourly)"
    nc.source = f"Copernicus CDS reanalysis-era5-single-levels, files in {raw}"
    nc.grd_file = str(grid)
    nc.period = f"{hours[0]:%Y-%m-%dT%H} to {hours[-1]:%Y-%m-%dT%H} UTC, hourly"
    nc.created = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    for n, t in enumerate(hours):
        a, b = inst[t], acc[t]
        ue, vn = to_model(a["u10"]), to_model(a["v10"])
        rec = {
            "tair": to_model(a["t2m"]) - 273.15,
            "rhum": np.clip(to_model(e_sat(a["d2m"]) / e_sat(a["t2m"])), 0.0, 1.0),
            "radsw": to_model(b["ssr"]) / 3600.0,
            "radlw": -to_model(b["str"]) / 3600.0,
            "radlw_in": to_model(b["strd"]) / 3600.0,
            "prate": np.maximum(to_model(b["tp"]), 0.0) * 1000.0 * 2.4,
            "uwnd": ue * np.cos(angle) + vn * np.sin(angle),
            "vwnd": -ue * np.sin(angle) + vn * np.cos(angle),
            "patm": to_model(a["msl"]),
        }
        nc["bulk_time"][n] = (t - ORIGIN) / datetime.timedelta(days=1)
        for name, val in rec.items():
            if not np.isfinite(val).all():
                raise ValueError(f"{t:%Y-%m-%d %H}h: {name} has NaN on the model grid")
            nc[name][n] = val
        if t.hour == 0:
            print(f"{t:%Y-%m-%d} done ({n + 1}/{len(hours)} hours)", flush=True)
    nc.close()
    print(f"wrote {out.name}")


if __name__ == "__main__":
    main()
