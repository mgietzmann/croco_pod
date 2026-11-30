"""croco-copernicus-login: log the Copernicus Marine Toolbox in from the workspace secrets file.
See alligator/design/copernicus_login.md."""

import argparse
import sys
from pathlib import Path

from alligator.copernicus_login import DEFAULT_SECRETS, login


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--secrets", metavar="FILE", help=f"secrets file (default: {DEFAULT_SECRETS})"
    )
    p.add_argument("--check", action="store_true", help="only check the stored login")
    p.add_argument(
        "--if-present",
        action="store_true",
        help="do nothing and exit 0 when the secrets file does not exist",
    )
    args = p.parse_args()
    secrets = Path(args.secrets) if args.secrets else DEFAULT_SECRETS
    if args.if_present and not args.check and not secrets.is_file():
        return 0
    try:
        valid = login(secrets, check_only=args.check)
    except (OSError, RuntimeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"Copernicus Marine credentials: {'valid' if valid else 'invalid'}")
    return 0 if valid else 1
