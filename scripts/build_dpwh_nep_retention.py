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


def compare_stages(projects, current_field, previous_field):
    toward = away = restored_house = 0
    for row in projects:
        nep = row["nep_php"]
        current = abs(row[current_field] - nep)
        previous = abs(row[previous_field] - nep)
        toward += current < previous
        away += current > previous
        if current_field == "bicam_php":
            house = row["house_php"]
            restored_house += previous < abs(house - nep) and row[current_field] == house
    return toward, away, restored_house if current_field == "bicam_php" else ""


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

    def summarize(year, scope, stage, amounts, comparison=("", "", "")):
        amounts = list(amounts)
        original = [row for row in amounts if row[0] > 0]
        distance = [abs(later - nep) for nep, later in amounts]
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
            sum(delta > 0 for delta in distance), sum(distance), *comparison,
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
        for stage, field, prior_field in (
            ("House bill", "house_php", "nep_php"),
            ("Senate bill", "senate_php", "house_php"),
            ("Ratified bicam", "bicam_php", "senate_php"),
        ):
            summarize(
                2027, scope, stage,
                ((row["nep_php"], row[field]) for row in projects),
                compare_stages(projects, field, prior_field),
            )

    with (PREVIEW / "dpwh-nep-retention-summary.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow([
            "year", "scope", "stage", "nep_lines", "nep_php", "still_funded_lines",
            "same_amount_lines", "original_php_retained", "stage_funded_lines",
            "stage_php", "nep_zero_funded_lines", "nep_zero_funded_php",
            "increased_lines", "reduced_lines", "zeroed_lines", "increase_php",
            "reduction_on_funded_lines_php", "reduction_on_zeroed_lines_php",
            "lines_different_from_nep", "absolute_change_from_nep_php",
            "lines_closer_to_nep_than_prior_stage", "lines_farther_from_nep_than_prior_stage",
            "senate_moves_closer_restored_to_house_amount",
        ])
        writer.writerows(metrics)

    changes = [row for row in rows if row["nep_php"] > 0 and row["bicam_php"] != row["nep_php"]]
    with (PREVIEW / "dpwh-nep-retention-bicam-funding-changes.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow([
            "project_id", "title", "region", "office", "outcome", "nep_php",
            "house_php", "senate_php", "bicam_php", "change_from_nep_php", "nep_pdf", "bicam_pdf",
        ])
        for row in sorted(changes, key=lambda row: (row["nep_php"] - row["bicam_php"], row["id"])):
            delta = row["bicam_php"] - row["nep_php"]
            outcome = "Zeroed"
            if delta > 0:
                outcome = "Increased"
            elif row["bicam_php"] > 0:
                outcome = "Reduced"
            writer.writerow([
                row["id"], row["title"], row["region"], row["office"], outcome, row["nep_php"],
                row["house_php"], row["senate_php"], row["bicam_php"], delta,
                row["pdf_pages"].get("nep"), row["pdf_pages"].get("bicam"),
            ])


if __name__ == "__main__":
    main()
