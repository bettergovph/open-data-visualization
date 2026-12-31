#!/usr/bin/env python3
"""Build the retention summary CSV from a ratified BetterGov API snapshot.

Pass the directory of paginated DPWH API JSON responses. The FY2026
foreign-assisted crosswalk is transcribed from the DBM project schedules.
"""

import argparse
import csv
import json
from pathlib import Path


PREVIEW = Path(__file__).resolve().parents[1] / "static" / "nep-preview"
FAP = "Foreign-Assisted Projects"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    pages = sorted(args.snapshot.glob("*.json"))
    rows = [
        row
        for path in pages
        for row in json.loads(path.read_bytes())["data"]["rows"]
        if row["kind"] == "project"
    ]
    if not rows or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Check snapshot coverage and duplicate project IDs")

    metrics = []

    def summarize(year, scope, stage, amounts):
        amounts = list(amounts)
        original = [row for row in amounts if row[0] > 0]
        metrics.append([
            year, scope, stage,
            len(original), sum(nep for nep, _ in original),
            sum(later > 0 for _, later in original),
            sum(nep == later for nep, later in original),
            sum(min(nep, later) for nep, later in original),
            sum(later > 0 for _, later in amounts),
            sum(later for _, later in amounts),
            sum(nep == 0 and later > 0 for nep, later in amounts),
            sum(later for nep, later in amounts if nep == 0),
            sum(later > nep for nep, later in original),
            sum(0 < later < nep for nep, later in original),
            sum(later == 0 for _, later in original),
            sum(max(0, later - nep) for nep, later in original),
            sum(nep - later for nep, later in original if 0 < later < nep),
            sum(nep for nep, later in original if later == 0),
        ])

    with (PREVIEW / "dpwh-nep-retention-fy2026-fap.csv").open(newline="") as source:
        historical = list(csv.DictReader(source))
    summarize(2026, FAP, "Signed GAA", (
        (int(row["nep_php"]), int(row["gaa_php"])) for row in historical
    ))
    scopes = {
        "All matched project rows": rows,
        FAP: [row for row in rows if FAP in row["headings"]],
    }
    for scope, projects in scopes.items():
        for stage, field in (
            ("House bill", "house_php"), ("Senate bill", "senate_php"),
            ("Ratified bicam", "bicam_php"),
        ):
            summarize(2027, scope, stage, (
                (row["nep_php"], row[field]) for row in projects
            ))

    with (PREVIEW / "dpwh-nep-retention-summary.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow([
            "year", "scope", "stage", "nep_lines", "nep_php", "still_funded_lines",
            "same_amount_lines", "original_php_retained", "stage_funded_lines",
            "stage_php", "nep_zero_funded_lines", "nep_zero_funded_php",
            "increased_lines", "reduced_lines", "zeroed_lines", "increase_php",
            "reduction_on_funded_lines_php", "reduction_on_zeroed_lines_php",
        ])
        writer.writerows(metrics)


if __name__ == "__main__":
    main()
