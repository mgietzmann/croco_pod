"""croco-ibc: initial and boundary files from an ocean reanalysis with croco_pytools,
fixed and checked. See alligator/design/ibc.md."""

import argparse
import logging
import sys

from alligator.ibc import make_ibc


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ibc_ini", help="pytools ibc.ini (croco_files_dir: grid and output)")
    p.add_argument("--no-ini", action="store_true", help="do not make the initial file")
    p.add_argument(
        "--no-bry", action="store_true", help="do not make the boundary file"
    )
    args = p.parse_args()
    # the library logs each step's summary; show it on stdout
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    try:
        made = make_ibc(args.ibc_ini, ini=not args.no_ini, bry=not args.no_bry)
    except (OSError, RuntimeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    for kind, path in made.items():
        print(f"{kind}: {path}")
    return 0
