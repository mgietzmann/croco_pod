"""croco-hrrr-ak: build a CROCO bulk-forcing file on a model grid from NOAA HRRR-Alaska (3 km).
See alligator/design/hrrr_ak.md."""

import argparse
import sys

from alligator.hrrr_ak import DEFAULT_CACHE, build


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", help="new NetCDF bulk file")
    p.add_argument("--grid", required=True, metavar="FILE", help="CROCO grid file")
    p.add_argument("--start", required=True, help="first hour, UTC (YYYY-MM-DD[THH])")
    p.add_argument("--end", required=True, help="last hour, UTC (YYYY-MM-DD[THH])")
    p.add_argument(
        "--margin", type=float, default=1.0, help="degrees around the grid (default: 1)"
    )
    p.add_argument("--cache", metavar="DIR", help=f"default: {DEFAULT_CACHE}")
    p.add_argument(
        "--origin", default="1900-01-01", help="bulk_time origin (default: 1900-01-01)"
    )
    args = p.parse_args()
    try:
        out = build(
            args.out,
            grid=args.grid,
            start=args.start,
            end=args.end,
            margin=args.margin,
            cache=args.cache,
            origin=args.origin,
            progress=lambda msg: print(msg, flush=True),
        )
    except (OSError, RuntimeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"wrote {out} (and {out.name}.sources.md)")
    return 0
