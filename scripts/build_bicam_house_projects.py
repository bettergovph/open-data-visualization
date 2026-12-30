"""Publish House-added DPWH project lines that bicam raised above the Senate bill."""

import csv
import json

from build_bicam_dpwh_restorations import OUTPUT as HOUSE_CUTS, read_json


STEM = HOUSE_CUTS.parent / "bicam-house-projects"


def build(snapshot):
    assert snapshot["meta"]["final"]
    rows = []
    for project in snapshot["rows"]:
        decision = snapshot["decisions"][project["id"]]
        house, senate, bicam = project["house_php"], project["senate_php"], decision["bicam_php"]
        assert house > senate
        if bicam <= senate:
            continue
        outcome = "Exact House amount" if bicam == house else (
            "Partly restored" if bicam < house else "Above House amount"
        )
        rows.append({
            **{key: project[key] for key in ("id", "title", "region", "office", "program", "house_php", "senate_php")},
            "bicam_php": bicam,
            "bicam_increase_php": bicam - senate,
            "outcome": outcome,
            "house_pdf": project["house_url"],
            "senate_pdf": project["senate_url"],
            "bicam_pdf": decision["report_url"],
        })
    rows.sort(key=lambda row: (-row["bicam_php"], row["id"]))
    return {"amounts_built_at": snapshot["meta"]["amounts_built_at"], "rows": rows}


if __name__ == "__main__":
    data = build(read_json(HOUSE_CUTS))
    STEM.with_suffix(".json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    with STEM.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=data["rows"][0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data["rows"])
    print(f"{len(data['rows']):,} raised lines, ₱{sum(row['bicam_php'] for row in data['rows']):,} in bicam.")
