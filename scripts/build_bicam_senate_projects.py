"""Publish the DPWH project lines that first received funding in the Senate bill."""

import argparse
import csv
import json
from pathlib import Path

from build_bicam_dpwh_restorations import DEPARTMENT, collect_pages, read_json


STATIC = Path(__file__).resolve().parents[1] / "static/nep-preview"
FILENAME = "bicam-senate-projects"


def build(snapshot):
    meta = read_json(snapshot / "index.json")["meta"]
    assert meta["final"] and read_json(snapshot / "index-end.json")["meta"] == meta
    pages = [read_json(path) for path in sorted((snapshot / DEPARTMENT).glob("*.json"))]
    assert pages and all(page["data"]["id"] == DEPARTMENT and page["meta"] == meta for page in pages)
    records = collect_pages(pages)

    candidates = [
        row for row in records.values()
        if row["kind"] == "project" and row["nep_php"] == row["house_php"] == 0 and row["senate_php"] > 0
    ]
    rows = []
    for row in candidates:
        bicam = row["bicam_php"]
        assert bicam >= 0
        if not bicam:
            continue
        rows.append({
            **{key: row[key] for key in ("id", "title", "region", "office", "nep_php", "house_php", "senate_php", "bicam_php")},
            "program": row["headings"][1],
            "retained_php": min(row["senate_php"], bicam),
            "senate_pdf": row["pdf_pages"]["senate"],
            "bicam_pdf": row["pdf_pages"]["bicam"],
        })
    rows.sort(key=lambda row: (-row["retained_php"], row["id"]))
    return {
        "amounts_built_at": meta["amounts_built_at"],
        "senate_count": len(candidates),
        "senate_php": sum(row["senate_php"] for row in candidates),
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Complete ratified BetterGov DPWH snapshot with both index reads")
    args = parser.parse_args()
    data = build(args.snapshot)
    (STATIC / (FILENAME + ".json")).write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    with (STATIC / (FILENAME + ".csv")).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=data["rows"][0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data["rows"])
    print(f"{len(data['rows']):,} funded lines, ₱{sum(row['retained_php'] for row in data['rows']):,} retained.")
