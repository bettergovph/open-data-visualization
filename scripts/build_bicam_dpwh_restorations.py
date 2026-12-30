"""Publish the House-added DPWH projects that the Senate cut or reduced."""

import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import re
import unicodedata
from zipfile import ZipFile

OUTPUT = Path(__file__).resolve().parents[1] / "static/nep-preview/bicam-dpwh-restorations.json"
DEPARTMENT = "department-of-public-works-and-highways"
APPROVED = {"decided", "carried_over"}
REVISIONS = ("amounts_built_at", "last_decision_at")


def read_json(path):
    return json.loads(path.read_bytes())


def read_projects(path):
    with ZipFile(path) as archive:
        entry, = [name for name in archive.namelist() if name.endswith("-projects.csv")]
        with io.TextIOWrapper(archive.open(entry), encoding="utf-8-sig", newline="") as stream:
            return [
                row for row in csv.DictReader(stream)
                if row["program"] == "dpwh" and row["inserted_by_house"] == "True"
            ]


def collect_pages(pages):
    total = pages[0]["data"]["items"]["total"]
    version = tuple(pages[0]["meta"][key] for key in REVISIONS)
    rows = {}
    offset = 0
    for page in pages:
        assert tuple(page["meta"][key] for key in REVISIONS) == version
        assert page["data"]["items"]["offset"] == offset
        assert page["data"]["items"]["total"] == total
        for row in page["data"]["rows"]:
            assert row["id"] not in rows
            rows[row["id"]] = row
        offset = len(rows)
    assert not pages[-1].get("next_cursor")
    assert offset == total
    return rows


def house_document_matches(index_path, baseline):
    def key(title, amount):
        return ("".join(unicodedata.normalize("NFKC", title).casefold().split()), Decimal(amount))

    house_keys = {
        row["id"]: key(row.get("house_title") or row["title"], row["house_php"])
        for row in baseline.values() if row["kind"] == "project" and row["house_php"] > 0
    }
    house_counts = Counter(house_keys.values())
    portal_rows = defaultdict(list)
    for row in read_json(index_path):
        if row["title"] and row["amount_php"] is not None:
            portal_rows[key(row["title"], row["amount_php"])].append(row)

    matches = {}
    for project_id, title_amount in house_keys.items():
        candidates = portal_rows.get(title_amount, [])
        if house_counts[title_amount] != 1 or len(candidates) != 1:
            continue
        record, = candidates
        code = record["code"]
        downloads = sum(document["status"] == "downloaded" for document in record["documents"])
        assert downloads == record["downloaded_count"]
        if downloads and code and re.fullmatch(r"2027DPWH-HGAB-\d+", code):
            matches[project_id] = {"code": code, "files": downloads}
    return matches


def build(archive, comparison_dir, index_path, approved_paths, house_documents=None):
    all_house_added = read_projects(archive)
    reduced = [
        row for row in all_house_added
        if int(row["senate_php"] or 0) < int(row["house_php"] or 0)
    ]
    baseline = collect_pages([read_json(path) for path in sorted(comparison_dir.glob("*.json"))])
    document_matches = house_document_matches(house_documents, baseline) if house_documents else {}
    approved_pages = [read_json(path) for path in approved_paths]
    approved = collect_pages(approved_pages)
    index = read_json(index_path)
    assert approved_pages[0]["data"]["id"] == DEPARTMENT
    assert all(approved_pages[0]["meta"][key] == index["meta"][key] for key in REVISIONS)
    department = next(entry for entry in index["data"]["departments"] if entry["id"] == DEPARTMENT)

    rows = []
    decisions = {}
    for source in reduced:
        id = "dpwh:" + source["id"]
        bicam = baseline[id]
        house = int(source["house_php"])
        senate = int(source["senate_php"] or 0)
        assert not source["nep_php"] and bicam["nep_php"] == 0
        assert bicam["house_php"] == house and bicam["senate_php"] == senate
        _, program, subprogram, *_ = bicam["headings"]
        rows.append({
            "id": id, "title": bicam["title"], "region": bicam["region"], "office": bicam["office"],
            "program": program, "subprogram": subprogram, "house_php": house, "senate_php": senate,
            "house_url": source["house_pdf_url"], "senate_url": source["senate_pdf_url"],
        })
        if id in document_matches:
            rows[-1]["house_documents"] = document_matches[id]
        if id in approved:
            decision = approved[id]
            assert decision["house_php"] == house and decision["senate_php"] == senate
            if index["meta"].get("final"):
                assert decision["kind"] == "project" and decision["bicam_php"] >= 0
                assert decision["status"] == ("changed" if decision["bicam_php"] != house else "unchanged")
                decisions[id] = {
                    "status": decision["status"], "bicam_php": decision["bicam_php"],
                    "report_url": decision.get("pdf_pages", {}).get("bicam"),
                }
            else:
                assert decision["status"] in APPROVED and decision["approved"]
                decisions[id] = {key: decision[key] for key in ("status", "bicam_php", "approved_at")}
    if index["meta"].get("final"):
        assert len(decisions) == len(rows)

    assert len(rows) == len({row["id"] for row in rows})
    assert rows and len(all_house_added) >= len(rows)
    return {
        "meta": {**{key: index["meta"][key] for key in REVISIONS}, "final": index["meta"].get("final", False),
                 "notice": index["meta"]["notice"], "fiscal_year": 2027},
        "department": {key: department[key] for key in
                       ("house_php", "senate_php", "bicam_php", "posting_delayed", "api_url", "url")},
        "house_added_count": len(all_house_added), "rows": rows, "decisions": decisions,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="BetterGov Senate third-reading dataset ZIP")
    parser.add_argument("comparison_dir", type=Path, help="All saved BetterGov DPWH comparison API pages")
    parser.add_argument("bicam_index", type=Path, help="Bicam summary API response")
    parser.add_argument("approved_pages", nargs="+", type=Path, help="Complete ratified DPWH pages, or legacy decided=true pages, in order")
    parser.add_argument("--house-documents", type=Path, help="House transparency archive download_index.json")
    args = parser.parse_args()
    payload = build(args.archive, args.comparison_dir, args.bicam_index, args.approved_pages, args.house_documents)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(payload['rows']):,} cut or reduced; {len(payload['decisions']):,} posted bicam amounts.")
