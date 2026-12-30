"""Build the posted House–Senate–bicam budget reversal snapshot."""

import argparse
from collections import Counter
import json
from pathlib import Path

from build_bicam_dpwh_restorations import APPROVED, REVISIONS, collect_pages, read_json

OUTPUT = Path(__file__).resolve().parents[1] / "static/nep-preview/bicam-budget-reversals.json"


def all_page_rows(pages):
    rows = []
    total = pages[0]["data"]["items"]["total"]
    revision = tuple(pages[0]["meta"][key] for key in REVISIONS)
    for page in pages:
        items = page["data"]["items"]
        assert tuple(page["meta"][key] for key in REVISIONS) == revision
        assert items["total"] == total and items["offset"] == len(rows)
        assert items["returned"] == len(page["data"]["rows"])
        rows.extend(page["data"]["rows"])
    assert len(rows) == total and not pages[-1].get("next_cursor")
    return rows


def build(directory, *, include_all=False):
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
        records = all_page_rows(pages) if include_all else collect_pages(pages).values()
        id_counts = Counter(row["id"] for row in records)
        for row in records:
            assert row["approved"] and row["status"] in APPROVED
            house, senate, bicam = (row[key] for key in ("house_php", "senate_php", "bicam_php"))
            if row.get("only_in") == "rest" or row.get("set_by_projects") or min(house, senate, bicam) < 0:
                continue
            senate_move, bicam_move = senate - house, bicam - senate
            if not include_all and senate_move * bicam_move >= 0:
                continue
            rows.append({
                "id": row["id"], "department": dept["name"], "department_url": dept["url"],
                "agency": row["agency"], "title": row.get("title"),
                "headings": row["headings"], "class": row.get("expense_class"),
                "house_php": house, "senate_php": senate, "bicam_php": bicam,
                "direction": ("up" if bicam_move > 0 else "down") if senate_move * bicam_move < 0 else None,
                "status": row["status"], "posting_delayed": dept["posting_delayed"],
                "approved_at": row["approved_at"], "pdf_pages": row["pdf_pages"],
            })
            if id_counts[row["id"]] > 1:
                rows[-1]["source_conflict"] = True
    rows.sort(key=lambda row: -abs(row["bicam_php"] - row["senate_php"]))
    return {"last_decision_at": index["meta"]["last_decision_at"], "rows": rows}


def build_ratified(directory):
    index = read_json(directory / "index.json")
    meta = index["meta"]
    assert meta == read_json(directory / "index-end.json")["meta"] and meta["final"]
    rows = []
    for dept in index["data"]["departments"]:
        pages = [read_json(path) for path in sorted((directory / dept["id"]).glob("*.json"))]
        assert pages and all(page["data"]["id"] == dept["id"] for page in pages)
        assert all(page["meta"] == meta for page in pages)
        records = all_page_rows(pages)
        id_counts = Counter(row["id"] for row in records)
        for row in records:
            house, senate, bicam = (row[key] for key in ("house_php", "senate_php", "bicam_php"))
            if house == senate == bicam or row.get("only_in") == "rest" or row.get("set_by_projects") or min(house, senate, bicam) < 0:
                continue
            item = {
                "id": row["id"], "department": dept["name"], "department_url": dept["url"],
                "agency": row["agency"], "title": row.get("title"), "kind": row["kind"],
                "headings": row["headings"], "class": row.get("expense_class"),
                "house_php": house, "senate_php": senate, "bicam_php": bicam,
            }
            if id_counts[row["id"]] > 1:
                item["source_conflict"] = True
            elif report_url := row.get("pdf_pages", {}).get("bicam"):
                item["report_url"] = report_url
            rows.append(item)
    rows.sort(key=lambda row: -abs(row["bicam_php"] - row["senate_php"]))
    return {**{key: meta[key] for key in REVISIONS}, "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot_dir", type=Path, help="Summary and all posted, House–Senate-differing department pages")
    parser.add_argument("--ratified", action="store_true", help="Use complete committee report department pages")
    args = parser.parse_args()
    if args.ratified:
        payload = build_ratified(args.snapshot_dir)
        output = OUTPUT.with_name("bicam-posted-comparison.json")
    else:
        payload = build(args.snapshot_dir)
        output = OUTPUT
    output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(payload['rows']):,} budget records.")
