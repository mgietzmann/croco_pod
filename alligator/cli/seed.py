"""croco-seed: create a new CROCO configuration folder. See alligator/design/seed.md."""

import argparse
import sys

from alligator.seed import seed_config


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", help="configuration folder to create; must not exist")
    p.add_argument(
        "--croco-in",
        metavar="SUFFIX",
        help="copy $CROCO_DIR/TEST_CASES/croco.in.SUFFIX (default: OCEAN/croco.in)",
    )
    args = p.parse_args()
    try:
        copied = seed_config(args.dest, croco_in=args.croco_in)
    except (OSError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    for dst, src in copied.items():
        print(f"{dst}  <-  {src}")
    return 0
