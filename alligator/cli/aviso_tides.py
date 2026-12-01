"""croco-aviso-tides: download FES tide heights and currents from AVISO+ and crop them for
croco_pytools' make_tides.py. See alligator/design/aviso_tides.md."""

import argparse
import sys

from alligator.aviso_tides import DEFAULT_CACHE, DEFAULT_SECRETS, DEFAULT_WAVES, fetch


def _tides_ini(out, files: dict) -> str:
    """The [Tide_Input_Files] block for tides.ini, from fetch()'s result."""
    wave, paths = next(iter(files.items()))
    pattern = {
        k: str(p.relative_to(out)).replace(f"{wave.lower()}.nc", "<tide_wave>.nc")
        for k, p in paths.items()
    }
    return (
        "[Tide_Input_Files]\n"
        "tide_reader = fes2022\n"
        "tide_type = Amp_Phase\n"
        f"tide_dir = {out.resolve()}/\n"
        "tide_multi_files = True\n"
        "tide_multi_files_waves_separated = True\n"
        f"tide_multi_files_elev_file = {pattern['h']}\n"
        f"tide_multi_files_u_file = {pattern['u']}\n"
        f"tide_multi_files_v_file = {pattern['v']}\n"
    )


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", help="new folder for the cropped files")
    where = p.add_mutually_exclusive_group(required=True)
    where.add_argument(
        "--grid", metavar="FILE", help="CROCO grid file; box from lon_rho/lat_rho"
    )
    where.add_argument(
        "--box", nargs=4, type=float, metavar=("W", "E", "S", "N"), help="box [degrees]"
    )
    p.add_argument(
        "--waves",
        default=",".join(DEFAULT_WAVES),
        help=f"comma-separated wave names (default: {','.join(DEFAULT_WAVES)})",
    )
    p.add_argument(
        "--margin",
        type=float,
        default=1.0,
        help="degrees added on every side (default: 1)",
    )
    p.add_argument("--secrets", metavar="FILE", help=f"default: {DEFAULT_SECRETS}")
    p.add_argument("--cache", metavar="DIR", help=f"default: {DEFAULT_CACHE}")
    args = p.parse_args()
    try:
        files = fetch(
            args.out,
            [w for w in args.waves.split(",") if w.strip()],
            grid=args.grid,
            box=tuple(args.box) if args.box else None,
            margin=args.margin,
            secrets=args.secrets,
            cache=args.cache,
        )
    except (OSError, RuntimeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    out = next(iter(next(iter(files.values())).values())).parent.parent
    print(f"wrote {len(files)} waves to {out}; for tides.ini:\n")
    print(_tides_ini(out, files))
    return 0
