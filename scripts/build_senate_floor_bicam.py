"""Match the Senate floor explorer's annex rows to the ratified DPWH report."""

import argparse
import json
from pathlib import Path

from build_bicam_dpwh_restorations import DEPARTMENT, collect_pages, read_json
from build_senate_floor_proposals import OUTPUT as FLOOR_DATA


OUTPUT = FLOOR_DATA.with_name("senate-floor-bicam.json")
# The floor register names these projects and the transcript also identifies their loans.
NAMED_FLOOR_TRACES = {
    "38": ("dpwh:house-reading:15", "ADB Loan No. 4432-PHI", "000619"),
    "39": ("dpwh:house-reading:24", "KEDCF Loan No. PHL-27", "000620"),
}


def build(snapshot):
    meta = read_json(snapshot / "index.json")["meta"]
    assert meta["final"] and read_json(snapshot / "index-end.json")["meta"] == meta
    pages = [read_json(path) for path in sorted((snapshot / DEPARTMENT).glob("*.json"))]
    assert pages and all(page["data"]["id"] == DEPARTMENT and page["meta"] == meta for page in pages)
    records = collect_pages(pages)

    floor = read_json(FLOOR_DATA)
    senate_projects = read_json(FLOOR_DATA.with_name("bicam-senate-projects.json"))
    assert senate_projects["amounts_built_at"] == meta["amounts_built_at"]
    senate_group = {row["id"]: row for row in senate_projects["rows"]}
    outcomes = {}
    for key, project in floor["projects"].items():
        # The bicam feed keeps the second-reading ID for a line carried into third reading.
        prefix = "senate-r3-dpwh-"
        assert key.startswith(prefix)
        id_ = "dpwh:senate-r2-dpwh-" + key.removeprefix(prefix)
        row = records[id_]
        assert row["kind"] == "project" and row["nep_php"] == row["house_php"] == 0
        assert row["title"] == project["title"] and row["senate_php"] == project["senate_php"]
        assert row["pdf_pages"]["senate"] == project["senate_pdf_url"]
        assert row["bicam_php"] >= 0
        if row["bicam_php"]:
            assert row["bicam_php"] == senate_group[id_]["bicam_php"]
        outcomes[key] = {"id": id_, "bicam_php": row["bicam_php"], "bicam_pdf": row["pdf_pages"].get("bicam")}

    named = {}
    fap_rows = read_json(FLOOR_DATA.with_name("bicam-posted-comparison.json"))
    assert fap_rows["amounts_built_at"] == meta["amounts_built_at"]
    comparison_ids = {row["id"] for row in fap_rows["rows"] if row["department_url"].endswith("/" + DEPARTMENT)}
    components = {item["register_id"]: item for proposal in floor["proposals"] if proposal["id"] == "lacson"
                  for item in proposal["components"]}
    for register_id, (id_, loan, turn) in NAMED_FLOOR_TRACES.items():
        row = records[id_]
        item = components[register_id]
        assert id_ in comparison_ids and row["kind"] == "project" and loan in row["title"]
        assert "Foreign-Assisted Projects" in row["headings"]
        assert row["senate_php"] > row["house_php"] > row["bicam_php"] >= 0
        named[register_id] = {
            **{key: row[key] for key in ("id", "title", "region", "office", "house_php", "senate_php", "bicam_php")},
            "floor_php": item["floor_php"], "component_id": item["id"], "name": item["label"].removesuffix(" (restore)"),
            "floor_url": f"https://tordecilla.github.io/budget-hearings-2026/records/113/#asr-{turn}",
            "house_pdf": row["pdf_pages"]["house"], "senate_pdf": row["pdf_pages"]["senate"],
            "bicam_pdf": row["pdf_pages"]["bicam"],
        }
    return {"amounts_built_at": meta["amounts_built_at"], "projects": outcomes, "named": named}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Complete ratified BetterGov DPWH snapshot with both index reads")
    args = parser.parse_args()
    data = build(args.snapshot)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(data['projects']):,} annex matches and {len(data['named'])} named floor traces.")
