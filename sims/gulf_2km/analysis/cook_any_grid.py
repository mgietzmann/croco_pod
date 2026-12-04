"""Run the 4 km Cook Inlet analyses (sims/gulf/04_rivers: cook_exchange.py, estuarine.py) on any grid.

Those scripts hardcode their cross-inlet sections as 4 km grid rows. Here the sections are found on the
run's own grid at the same face latitudes (60.764 Forelands, 60.225 mid inlet, 59.577 lower inlet) as the
contiguous run of faces wet on both sides around the 4 km section's middle longitude, and the upper-inlet
seed cell as the cell nearest 61.178N 150.517W. Then the original main() runs unchanged.

Also `cross`: depth-mean salinity of each column across each section (mean of the given days), west to
east, to see side-to-side structure.

Usage:
  python cook_any_grid.py exchange RUN_DIR BASE_DIR SOURCES_DIR
  python cook_any_grid.py estuarine RUN_DIR SOURCES_DIR FIRST_DAY LAST_DAY
  python cook_any_grid.py cross RUN_DIR SOURCES_DIR FIRST_DAY LAST_DAY
"""

import sys
from pathlib import Path

import numpy as np
import xarray as xr

GULF = Path(__file__).resolve().parents[2] / "gulf" / "04_rivers"
sys.path.insert(0, str(GULF))

# 4 km sections: face latitude, middle longitude of the 4 km channel faces
SECTIONS_LL = {"Forelands": (60.764, -151.52), "mid inlet (Kalgin)": (60.225, -152.14), "lower inlet": (59.577, -152.45)}
UPPER_LL = (61.178, -150.517)


def sections(grd):
    lon, lat, m = grd.lon_rho.values, grd.lat_rho.values, grd.mask_rho.values > 0.5
    face_lat = 0.5 * (lat[:-1, 0] + lat[1:, 0])
    out = {}
    for name, (fl, lo) in SECTIONS_LL.items():
        j = int(np.argmin(np.abs(face_lat - fl)))
        wet = m[j] & m[j + 1]
        i = int(np.argmin(np.abs(lon[j] - lo)))
        assert wet[i], f"{name}: middle face not wet"
        i0 = i1 = i
        while wet[i0 - 1]:
            i0 -= 1
        while wet[i1 + 1]:
            i1 += 1
        out[name] = (j, i0, i1)
    upper = np.unravel_index(np.argmin(np.hypot(lat - UPPER_LL[0], lon - UPPER_LL[1])), lat.shape)
    assert m[upper]
    return out, (int(upper[0]), int(upper[1]))


def cross(run, src, d0, d1):
    from estuarine import clean

    grd = xr.open_dataset(src / "croco_grd_rivers.nc")
    secs, _ = sections(grd)
    lon, h = grd.lon_rho.values, grd.h.values
    avg = xr.open_dataset(run / "croco_avg.nc", decode_times=False)
    days = range(d0 - 1, min(d1, avg.sizes["time"]))
    hc, cs = float(avg.hc), avg.Cs_w.values
    n = len(cs) - 1
    sw = (np.arange(n + 1) - n) / n
    print(f"depth-mean salinity across sections, {run}, mean of days {d0}-{min(d1, avg.sizes['time'])}, west -> east")
    for name, (j, i0, i1) in secs.items():
        ii = np.arange(i0, i1 + 1)
        acc = 0.0
        for k in days:
            s = 0.5 * (clean(avg.salt[k, :, j, ii]) + clean(avg.salt[k, :, j + 1, ii]))
            zeta = 0.5 * (clean(avg.zeta[k, j, ii]) + clean(avg.zeta[k, j + 1, ii]))
            hf = 0.5 * (h[j, ii] + h[j + 1, ii])
            zw = np.array([zeta + (zeta + hf) * (hc * a + hf * c) / (hc + hf) for a, c in zip(sw, cs)])
            hz = np.diff(zw, axis=0)
            acc = acc + (s * hz).sum(0) / hz.sum(0)
        sm = acc / len(days)
        x = lon[j, ii]
        third = max(1, len(ii) // 3)
        print(f"  {name}: row {j}, {len(ii)} columns, lon {x[0]:.2f}..{x[-1]:.2f}; "
              f"west third {sm[:third].mean():.2f}, east third {sm[-third:].mean():.2f}, "
              f"west - east {sm[:third].mean() - sm[-third:].mean():+.2f}, range {sm.min():.2f}..{sm.max():.2f}")  # fmt: skip
        print("    " + " ".join(f"{v:.1f}" for v in sm))


def main() -> None:
    mode = sys.argv[1]
    if mode == "cross":
        cross(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
        return
    import cook_exchange
    import estuarine

    src = Path(sys.argv[4] if mode == "exchange" else sys.argv[3])
    secs, upper = sections(xr.open_dataset(src / "croco_grd_rivers.nc"))
    print("sections (row, first i, last i):", secs, "upper cell", upper)
    mod = cook_exchange if mode == "exchange" else estuarine
    mod.SECTIONS = secs
    if mode == "exchange":
        mod.UPPER_CELL = upper
    sys.argv = [mod.__file__] + sys.argv[2:]
    mod.main()


if __name__ == "__main__":
    main()
