"""Command-line entrypoint for form5500-audit."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Sequence

from form5500_audit.across_years import audit_across_years
from form5500_audit.identities import (
    DEFAULT_BIG_GAP_DOLLARS,
    DEFAULT_TOLERANCE_DOLLARS,
    audit_identities,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="form5500-audit",
        description="Deterministic accounting-identity and cross-year roll-forward auditor for US DOL Form 5500 CSVs.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_id = sub.add_parser("identities", help="Check 29 within-filing accounting identities across Schedule H, I, and 5500-SF.")
    p_id.add_argument("data_dir", type=Path, help="Folder containing unzipped Form 5500 CSVs (Latest or All).")
    p_id.add_argument("out_dir", type=Path, help="Folder where counts, fails, and examples will be written.")
    p_id.add_argument("--form-year", default=None, help="4-digit form year (inferred from CSV filenames if omitted).")
    p_id.add_argument("--tolerance", type=int, default=DEFAULT_TOLERANCE_DOLLARS, help="Allowed dollar tolerance (default: 1).")
    p_id.add_argument("--big-gap", type=int, default=DEFAULT_BIG_GAP_DOLLARS, help="Large-discrepancy threshold in dollars (default: 1000).")
    p_id.add_argument("--quiet", action="store_true", help="Suppress stdout summary output.")

    p_ay = sub.add_parser("across-years", help="Compare opening total/net assets against prior-year closing figures.")
    p_ay.add_argument("current_dir", type=Path, help="Folder containing current-year unzipped Form 5500 CSVs.")
    p_ay.add_argument("prior_dir", type=Path, help="Folder containing prior-year unzipped Form 5500 CSVs.")
    p_ay.add_argument("out_dir", type=Path, help="Folder where cross-year counts, fails, and examples will be written.")
    p_ay.add_argument("--tolerance", type=int, default=DEFAULT_TOLERANCE_DOLLARS, help="Allowed dollar tolerance (default: 1).")
    p_ay.add_argument("--big-gap", type=int, default=DEFAULT_BIG_GAP_DOLLARS, help="Large-discrepancy threshold in dollars (default: 1000).")
    p_ay.add_argument("--quiet", action="store_true", help="Suppress stdout summary output.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "identities":
            result = audit_identities(
                args.data_dir,
                args.out_dir,
                form_year=args.form_year,
                tolerance_dollars=args.tolerance,
                big_gap_dollars=args.big_gap,
            )
        else:
            result = audit_across_years(
                args.current_dir,
                args.prior_dir,
                args.out_dir,
                tolerance_dollars=args.tolerance,
                big_gap_dollars=args.big_gap,
            )
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not args.quiet:
        sys.stdout.write(result["report"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
