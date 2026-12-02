"""croco-rivers: CROCO river point sources from GloFAS for a model grid, with review maps.
See alligator/design/rivers.md."""

import argparse
import sys

from alligator.rivers import build


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "config", help="TOML config of the sim (e.g. sims/<sim>/rivers.toml)"
    )
    p.add_argument("out", help="new output folder (must not exist)")
    p.add_argument(
        "--preview",
        action="store_true",
        help="write only the review maps and tables, no CROCO files",
    )
    args = p.parse_args()
    try:
        s = build(args.config, args.out, preview=args.preview)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(
        f"rivers found: {s['rivers_found']} ({s['flow_glofas_found']:.0f} m3/s GloFAS)\n"
        f"rivers kept: {s['rivers_kept']} ({s['flow_glofas_kept']:.0f} m3/s GloFAS)\n"
        f"sources: {s['sources']} ({s['flow_sources']:.0f} m3/s after gauges and overrides)\n"
        f"short channels: {s['short_channels']}\n"
        f"carved sources (coastal cell dries in wet_reference): {s['carved_sources']}"
    )
    print(f"review items ({len(s['review'])}):")
    for item in s["review"]:
        print(f"  - {item}")
    print(f"wrote {s['out']}{' (preview)' if args.preview else ''}")
    return 0
