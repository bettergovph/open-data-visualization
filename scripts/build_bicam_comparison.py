"""Build the FY2027 hearing and posted-budget chart snapshots."""

import argparse
from collections import Counter, defaultdict
import csv
from html import unescape
import io
import json
from pathlib import Path
import re
from urllib.parse import urljoin
from zipfile import ZipFile

from build_bicam_budget_reversals import build as build_posted
from build_bicam_dpwh_restorations import DEPARTMENT, REVISIONS, collect_pages, read_json

STATIC = Path(__file__).resolve().parents[1] / "static/nep-preview"
HEARING_INDEX = "https://tordecilla.github.io/budget-hearings-2026/bicam-summary/"
SENATE_SOURCE = "https://budget.bettergov.ph/senate/2027/data"
AMOUNT_KEYS = ("house_php", "senate_php")
# These docket labels are shorter than the headings printed in the bills.
LABEL_ALIASES = {
    "Community-based statistics": ("Community-Based Monitoring System",),
    "Infrastructure maintenance and rehabilitation": ("Maintenance, Repair and Rehabilitation of Infrastructure Facilities",),
    "Feasibility studies and engineering": ("Pre-Feasibility Study, Feasibility Study, Preliminary and Detailed Engineering",),
    "Right-of-way payments": ("Payments of Right-of-Way (ROW)",),
    "Asset preservation": ("Asset Preservation Program",),
    "Network development": ("Network Development Program",),
    "Flood management": ("Flood Management Program",),
    "Protective services for people in difficult circumstances": (
        "Protective Services for Individuals and Families in Difficult Circumstances",
    ),
    "Farm-to-market roads in key production areas": (
        "Repair/Rehabilitation and Construction of Farm-to-Market Roads in Designated Key Production Areas",
    ),
    "National building program": ("Buildings And Other Structures",),
    "Presidential assistance to farmers and fisherfolk": ("Presidential Assistance for Farmers and Fisherfolk Program",),
    "New school personnel positions": ("Creation of Teaching and Non-Teaching Positions",),
    "Elementary school operations": ("Operation of Schools - Elementary (Kinder to Grade 6)",),
    "Junior high school operations": ("Operation of Schools - Junior High School (Grade 7 to Grade 10)",),
    "Senior high school operations": ("Operation of Schools - Senior High School (Grade 11 to Grade 12)",),
}
DIRECT_LINES = {
    "Zero balance billing in local government hospitals": ("department-of-health", "s:3498896157"),
}
# The displayed headline totals include the separately classified amounts below.
COMBINED_LINES = {
    "Medical Assistance Program": (
        "department-of-health", "ia:1079:13:2", 10_805_000,
    ),
    "Protective services for people in difficult circumstances": (
        "department-of-social-welfare-and-development", "ib:188:33:2", 54_980_000,
    ),
    "Philippine Health Insurance Corporation": (
        "budgetary-support-to-government-corporations", "ib:547:39:2", 32_290_000,
    ),
}
DPWH_LOCAL_PROGRAMS = {
    "Asset Preservation Program", "Network Development Program", "Bridge Program", "Flood Management Program",
}
DPWH_HEARING = "https://www.youtube.com/watch?v=4dN3u3TRew8&t="
DPWH_PROJECT_GROUPS = (
    ("u:dpwh-op-cssp", "Convergence and Special Support Program", False, 275_406_885_000),
    ("u:dpwh-fap-ap", "Asset Preservation Program", True, 564_457_000),
    ("u:dpwh-fap-ndp", "Network Development Program", True, 11_777_542_000),
    ("u:dpwh-fap-bridge", "Bridge Program", True, 1_507_279_000),
    ("u:dpwh-fap-flood", "Flood Management Program", True, 1_616_763_000),
)


def norm(label):
    return re.sub(r"[^a-z0-9]+", " ", label.lower()).strip()


def amount(value):
    return int(value) if value else None


def hearing_rows(path):
    html = path.read_text(encoding="utf-8")
    rows = []
    matches = re.findall(r'(<tr data-agency=[^>]+>)(.*?)</tr>', html, re.S)
    for attributes, cells in matches:
        values = {key: unescape(value) for key, value in re.findall(
            r'data-label="([^"]+)" data-value="([^"]*)"', cells
        )}
        date = re.search(r'digests/h(?:115|116|117)/"[^>]*>Dec (\d+), 2026</a>', cells)[1]
        decision = re.search(r'<td data-label="Decision">(.*?)</td>', cells, re.S)[1]
        decision = unescape(re.sub(r"<[^>]+>", "", decision.split("<span hidden")[0])).strip()
        links = re.findall(r'href="([^"]+/records/\d+#asr-[^"]+)"[^>]*>([\d:]+)</a>', cells)
        rows.append({
            "title": values["Item"],
            "agency": unescape(re.search(r'data-agency="([^"]+)"', attributes)[1]),
            "kind": re.search(r'data-kind="([^"]+)"', attributes)[1],
            "day": int(date), "status": decision,
            "hearing_house_php": amount(values["House bill"]),
            "hearing_senate_php": amount(values["Senate proposal"]),
            "bicam_php": amount(values["Bicam amount"]),
            "links": [[label, urljoin(HEARING_INDEX, url)] for url, label in links],
        })
    assert rows and {r["day"] for r in rows} == {12, 13, 14}
    assert len(rows) == html.count("<tr data-agency=")
    return rows


def dpwh_worksheet_rows(snapshot, comparison):
    source = "https://budget.bettergov.ph/bicam/2027/d/" + DEPARTMENT
    baseline = collect_pages([read_json(path) for path in sorted((comparison / DEPARTMENT).glob("*.json"))])
    posted = collect_pages([read_json(path) for path in sorted((snapshot / DEPARTMENT).glob("*.json"))])
    items = []
    for id_, program, assisted, bicam in DPWH_PROJECT_GROUPS:
        # A-5 prints Senate-only CSSP projects with the same program in capitals.
        # Include both label forms when reconstructing the full Senate amount.
        lines = [
            row for row in baseline.values()
            if row["kind"] == "project" and len(row["headings"]) >= 3
            and norm(row["headings"][1]) == norm(program)
            and (row["headings"][2] == "Foreign-assisted projects") == assisted
        ]
        assert lines
        house, senate = (sum(row[key] for row in lines) for key in AMOUNT_KEYS)
        change = posted[id_]
        assert change["status"] == "decided" and change["approved"]
        assert change["house_php"] == change["senate_php"] == 0
        assert house + change["bicam_php"] == bicam
        title = program + (" · foreign-assisted projects" if assisted else "")
        items.append((title, house, senate, bicam, source + "?item=" + id_, "08:38:55", 31135))

    for title, id_ in (
        ("Payments of contractual obligations", "ib:25:17:6"),
        ("Public-Private Partnership Strategic Support Fund", "dpwh:house-reading:16062"),
    ):
        row = posted[id_]
        assert row["status"] == "decided" and row["approved"]
        items.append((title, row["house_php"], row["senate_php"], row["bicam_php"],
                      source + "?item=" + id_, "08:37:42", 31062))

    return [{
        "title": title, "agency": "DPWH", "kind": "Item", "day": 14, "status": "Senate adopted",
        "house_php": house, "senate_php": senate, "bicam_php": bicam, "bill_source": SENATE_SOURCE,
        "links": [[time, DPWH_HEARING + str(second) + "s"], ["BetterGov detail", link]],
    } for title, house, senate, bicam, link, time, second in items]


def summary_matches(archive):
    matches = defaultdict(list)
    with ZipFile(archive) as source:
        name, = [name for name in source.namelist() if name.endswith("-general-summary.csv")]
        with io.TextIOWrapper(source.open(name), encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                label = row["agency"] if row["level"] == "agency" else row["department"]
                amounts = tuple(amount(row[key]) for key in AMOUNT_KEYS)
                if label and None not in amounts:
                    matches[norm(label)].append((*amounts, SENATE_SOURCE))
    return matches


def baseline_matches(directory, built_at):
    by_id = {}
    matches = defaultdict(list)
    for folder in sorted(directory.iterdir()):
        if not folder.is_dir() or folder.name.startswith("_"):
            continue
        totals = defaultdict(lambda: [0, 0])
        pages = sorted(folder.glob("*.json"))
        if not pages:
            continue
        url = read_json(pages[0])["data"]["url"]
        records = []
        for path in pages:
            page = read_json(path)
            assert page["meta"]["amounts_built_at"] == built_at
            assert page["data"]["id"] == folder.name
            records.extend(page["data"]["rows"])
        id_counts = Counter(row["id"] for row in records)
        for row in records:
            amounts = tuple(row[key] for key in AMOUNT_KEYS)
            destination = url
            if id_counts[row["id"]] == 1:
                destination += "?item=" + row["id"]
                by_id[(folder.name, row["id"])] = (*amounts, destination)
            if row.get("only_in") == "rest" or row.get("set_by_projects") or min(amounts) < 0:
                continue
            labels = {norm(label) for label in [row.get("title"), *row["headings"]] if label}
            for label in labels:
                matches[label].append((*amounts, destination))
                for scope in {row["agency"], ""}:
                    total = totals[(label, scope)]
                    total[0] += amounts[0]
                    total[1] += amounts[1]
            headings = row["headings"]
            if (
                folder.name == "department-of-public-works-and-highways" and row["kind"] == "project"
                and len(headings) >= 3 and headings[1] in DPWH_LOCAL_PROGRAMS
                and headings[2] != "Foreign-assisted projects"
            ):
                total = totals[(norm(headings[1]), "local programs")]
                total[0] += amounts[0]
                total[1] += amounts[1]
        for (label, _), total in totals.items():
            matches[label].append((*total, url))
    return by_id, matches


def match_bill(row, summary, matches, by_id):
    label = row["title"]
    house = row["hearing_house_php"]
    if label in COMBINED_LINES:
        department, item, coverage = COMBINED_LINES[label]
        h, s, url = by_id[(department, item)]
        assert h + coverage == house
        return house, s + coverage, url
    if label in DIRECT_LINES:
        return by_id[DIRECT_LINES[label]]
    if house is None or row["kind"] not in {"Agency", "Item"}:
        return None, None, None
    labels = [norm(label), *(norm(alias) for alias in LABEL_ALIASES.get(label, ()))]
    # Require the hearing's House amount and the bill label to agree. Multiple
    # candidates can resolve to the same pair, but competing amounts stay blank.
    sources = summary if row["kind"] == "Agency" or label == "Office of the Secretary" else matches
    candidates = [entry for key in labels for entry in sources[key] if entry[0] == house]
    if not candidates and sources is matches and len(labels[0].split()) >= 3:
        candidates = [
            entry for key, entries in sources.items() if key.startswith(labels[0] + " ")
            for entry in entries if entry[0] == house
        ]
    if len({s for _, s, _ in candidates}) == 1:
        return next((entry for entry in candidates if "?item=" in entry[2]), candidates[0])
    return None, None, None


def write_json(name, data):
    (STATIC / name).write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Summary and complete decided=true API pages by department")
    parser.add_argument("hearing_index_html", type=Path, help="Saved HTML of the public three-day hearing index")
    parser.add_argument("senate_archive", type=Path, help="BetterGov Senate third-reading ZIP")
    parser.add_argument("comparison", type=Path, help="Saved BetterGov House–Senate comparison API pages")
    args = parser.parse_args()
    posted = build_posted(args.snapshot, include_all=True)
    for row in posted["rows"]:
        for key in ("approved_at", "pdf_pages", "direction"):
            del row[key]
    index = read_json(args.snapshot / "index.json")
    assert posted["last_decision_at"] == index["meta"]["last_decision_at"]
    by_id, matches = baseline_matches(args.comparison, index["meta"][REVISIONS[0]])
    summary = summary_matches(args.senate_archive)
    hearings = hearing_rows(args.hearing_index_html)
    for row in hearings:
        row["house_php"], row["senate_php"], row["bill_source"] = match_bill(row, summary, matches, by_id)
    last_dpwh = max(i for i, row in enumerate(hearings) if row["agency"] == "DPWH")
    additions = dpwh_worksheet_rows(args.snapshot, args.comparison)
    assert not {r["title"] for r in additions} & {r["title"] for r in hearings if r["agency"] == "DPWH"}
    hearings[last_dpwh + 1:last_dpwh + 1] = additions
    write_json("bicam-hearing-comparison.json", {"source": HEARING_INDEX, "rows": hearings})
    write_json("bicam-posted-comparison.json", posted)
    print(f"{len(hearings):,} hearing records, {sum(r['bill_source'] is not None for r in hearings):,} matched to the published bills.")
    print(f"{len(posted['rows']):,} posted budget records.")
