"""Command-line entry point: load -> derive status -> check -> report."""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from src import config, report
from src.checks import run_all_checks
from src.loader import load_controls, load_requests
from src.status import add_request_state, build_control_readiness


def _parse_date(text):
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"invalid date '{text}', expected YYYY-MM-DD")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Track compliance evidence: derive request states and "
                    "control readiness, run checks, and write findings, a "
                    "readiness table and an auditor-view Markdown summary.")
    parser.add_argument(
        "--controls", type=Path, default=config.CONTROLS_PATH,
        help="path to the control master CSV (default: %(default)s)")
    parser.add_argument(
        "--requests", type=Path, default=config.REQUESTS_PATH,
        help="path to the evidence request CSV (default: %(default)s)")
    parser.add_argument(
        "--output-dir", type=Path, default=config.OUTPUT_DIR,
        help="folder for the output files (default: %(default)s)")
    parser.add_argument(
        "--as-of", type=_parse_date, default=config.AS_OF_DATE,
        help="reporting date, YYYY-MM-DD (default: %(default)s)")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    config.AS_OF_DATE = args.as_of  # status and checks read this at run time

    try:
        controls = load_controls(args.controls)
        requests = load_requests(args.requests)
    except (FileNotFoundError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2

    requests = add_request_state(requests)
    readiness = build_control_readiness(controls, requests)
    findings = run_all_checks(controls, requests, readiness)

    findings_path = report.write_findings(findings, args.output_dir)
    readiness_path = report.write_readiness(readiness, args.output_dir)
    summary = report.build_summary(
        controls, requests, readiness, findings, as_of=args.as_of)
    summary_path = report.write_summary(summary, args.output_dir)

    severity = findings["severity"].value_counts()
    breakdown = ", ".join(
        f"{s} {int(severity.get(s, 0))}" for s in report.SEVERITY_ORDER)
    counts = readiness["readiness"].value_counts()
    status = ", ".join(
        f"{r} {int(counts.get(r, 0))}" for r in report.READINESS_ORDER)
    print(f"Loaded {len(controls)} controls from {args.controls}")
    print(f"Loaded {len(requests)} evidence requests from {args.requests}")
    print(f"As-of date: {args.as_of:%Y-%m-%d}")
    print(f"Findings: {len(findings)} ({breakdown})")
    print(f"Readiness: {status}")
    print(f"Wrote: {findings_path}")
    print(f"Wrote: {readiness_path}")
    print(f"Wrote: {summary_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())