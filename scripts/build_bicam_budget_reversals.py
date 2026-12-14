"""Build the posted House–Senate–bicam budget reversal snapshot."""

import argparse
import json
from pathlib import Path

from build_bicam_dpwh_restorations import APPROVED, REVISIONS, collect_pages, read_json

OUTPUT = Path(__file__).resolve().parents[1] / "static/nep-preview/bicam-budget-reversals.json"


def build(directory):
    index = read_json(directory / "index.json")
    end = read_json(directory / "index-end.json")
    assert all(index["meta"][key] == end["meta"][key] for key in REVISIONS)
    departments = [
        dept for dept in index["data"]["departments"] if dept["decided"] or dept["carried_over"]
    ]
    rows = []
    for dept in departments:
        paths = sorted((directory / dept["id"]).glob("*.json"))
        assert paths
        pages = [read_json(path) for path in paths]
        assert all(page["data"]["id"] == dept["id"] for page in pages)
        assert all(pages[0]["meta"][key] == index["meta"][key] for key in REVISIONS)
        for row in collect_pages(pages).values():
            assert row["approved"] and row["status"] in APPROVED
            house, senate, bicam = (row[key] for key in ("house_php", "senate_php", "bicam_php"))
            if row.get("only_in") == "rest" or row.get("set_by_projects") or min(house, senate, bicam) < 0:
                continue
            senate_move, bicam_move = senate - house, bicam - senate
            if senate_move * bicam_move >= 0:
                continue
            rows.append({
                "id": row["id"], "department": dept["name"], "department_url": dept["url"],
                "agency": row["agency"], "title": row.get("title"),
                "headings": row["headings"], "class": row.get("expense_class"),
                "house_php": house, "senate_php": senate, "bicam_php": bicam,
                "direction": "up" if bicam_move > 0 else "down",
                "status": row["status"], "posting_delayed": dept["posting_delayed"],
                "approved_at": row["approved_at"], "pdf_pages": row["pdf_pages"],
            })
    assert len(rows) == len({(row["department_url"], row["id"]) for row in rows})
    rows.sort(key=lambda row: -abs(row["bicam_php"] - row["senate_php"]))
    return {"last_decision_at": index["meta"]["last_decision_at"], "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot_dir", type=Path, help="Summary and all posted, House–Senate-differing department pages")
    args = parser.parse_args()
    payload = build(args.snapshot_dir)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(payload['rows']):,} posted bicam reversals.")
