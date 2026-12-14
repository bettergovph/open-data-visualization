"""Build the FY2027 Senate floor proposal explorer from the saved NEP analysis CSVs."""

import argparse
import csv
import json
from pathlib import Path
import re

OUTPUT = Path(__file__).resolve().parents[1] / "static/nep-preview/senate-floor-proposals.json"
VIDEO = "https://www.youtube.com/watch?v=J-8Eyf5XKNQ"
ROAD_TITLE = re.compile(r"\b(?:road|roads|rd|highway|bridge|paving|chainage|sta)\b", re.I)


def build(directory):
    def read(name):
        with (directory / name).open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    source = read("projects.csv")
    by_id = {row["senate_id"]: row for row in source}
    assert len(source) == len(by_id) == 1062
    assert sum(int(row["senate_php"]) for row in source) == 51_231_452_540

    def ids(rows):
        result = list(dict.fromkeys(row["senate_id"] for row in rows))
        assert set(result) <= by_id.keys()
        return result

    def component(key, label, amount=None, *, note="", candidates=(), example=()):
        pool = ids(candidates)
        selected = ids(example)
        assert set(selected) <= set(pool)
        if selected and amount is not None:
            assert sum(int(by_id[id]["senate_php"]) for id in selected) == amount
        return {"id": key, "label": label, "floor_php": amount, "note": note,
                "candidate_ids": pool, "example_ids": selected}

    def proposal(key, name, title, time, note, components):
        seconds = sum(int(value) * 60**i for i, value in enumerate(reversed(time.split(":"))))
        return {"id": key, "name": name, "title": title, "floor_url": f"{VIDEO}&t={seconds}s",
                "floor_time": time, "note": note, "components": components}

    geography = read("majority_geographic_project_matches.csv")

    def place(name):
        return [row for row in geography if row["matched_location"] == name]

    def region(name):
        return [row for row in source if row["region"] == name]

    gatchalian = read("gatchalian_floor_program_totals_exact_fit_example.csv")
    valenzuela = place("Valenzuela")
    bukidnon = place("Bukidnon")
    bukidnon_ids = set(ids(bukidnon))

    def gatchalian_program(key, label, program, amount, note):
        selected = [row for row in gatchalian if row["component"] == program]
        pool = [row for row in valenzuela if row["program"] == program] + selected
        return component(key, label, amount, note=note, candidates=pool, example=selected)

    raffy = read("raffy_tulfo_floor_anchored_3b_example.csv")

    def raffy_region(key, name, amount):
        return component(
            key, name, amount, candidates=[row for row in region(name) if ROAD_TITLE.search(row["title"])],
            example=[row for row in raffy if row["component"] == name],
            note="Road-related titles in the stated region. The floor speaker described an agricultural purpose "
                 "but gave no project titles, so these rows need a written schedule to verify that purpose or membership.",
        )

    proposals = [
        proposal("gatchalian", "Sherwin Gatchalian", "Infrastructure in three DPWH programs", "02:10:31",
                 "Gatchalian gave program totals of ₱3.13 billion. Valenzuela is a geographic lead from the analysis.",
                 [
                     gatchalian_program("network", "Network Development", "Network Development Program", 250_000_000,
                                        "All 17 flagged Valenzuela lines under this program total exactly ₱250 million."),
                     gatchalian_program("convergence", "Convergence and Special Support",
                                        "CONVERGENCE AND SPECIAL SUPPORT PROGRAM", 2_600_000_000,
                                        "All 11 flagged Valenzuela lines in this program total ₱2.54 billion. "
                                        "The example includes a ₱60 million line in Parañaque to make an exact fit."),
                     gatchalian_program("flood", "Flood Management", "Flood Management Program", 280_000_000,
                                        "Seven Valenzuela lines are eligible under the location and program screen. "
                                        "Three different subsets reach exactly ₱280 million. One is shown."),
                 ]),
        proposal("raffy-tulfo", "Raffy Tulfo", "Agriculture-related infrastructure in three regions", "04:15:10",
                 "The floor record states ₱2.30 billion across three regions. The exact-fit examples reproduce those amounts.",
                 [raffy_region("region-ii", "Region II", 900_000_000),
                  raffy_region("region-iv-a", "Region IV-A", 1_000_000_000),
                  raffy_region("region-i", "Region I", 400_000_000)]),
        proposal("zubiri", "Migz Zubiri", "Bukidnon and Northern Mindanao infrastructure", "02:18:23",
                 "Zubiri named Region X and Bukidnon and described roads, bridges, water systems and evacuation centers. "
                 "The floor remarks give no amount or itemized list.",
                 [component("bukidnon", "Bukidnon", candidates=bukidnon,
                            note="Projects identified by the province, its municipalities or its engineering offices."),
                  component("other-region-x", "Other Region X projects",
                            candidates=[row for row in region("Region X") if row["senate_id"] not in bukidnon_ids],
                            note="The floor also named Region X more broadly.")]),
        proposal("escudero", "Francis Escudero", "DPWH infrastructure", "04:02:43",
                 "The floor record gives a ₱980 million DPWH request. A separate ₱300 million request for Sorsogon "
                 "went through the Local Government Support Fund and falls outside this DPWH project list.",
                 [component("sorsogon", "DPWH request and Sorsogon location lead", 980_000_000,
                            candidates=place("Sorsogon"),
                            note="These projects are located in Sorsogon. The remarks did not specify Sorsogon "
                                 "for the ₱980 million DPWH request.")]),
        proposal("villanueva", "Joel Villanueva", "Regional infrastructure requests", "02:51:06",
                 "Villanueva named these five regions among others and said he would forward supporting documents "
                 "to the Legislative Budget Research and Monitoring Office. The floor record gives no amounts by region.",
                 [component(key, name, candidates=region(name),
                            note="This screen includes every flagged project filed in the named region.")
                  for key, name in [("ncr", "NCR"), ("region-iii", "Region III"), ("region-vi", "Region VI"),
                                    ("region-vii", "Region VII"), ("region-xi", "Region XI")]]),
        proposal("lapid", "Lito Lapid", "Local infrastructure and development requests", "03:59:50",
                 "The Finance chair summarized a written request for infrastructure, local development and social services. "
                 "The floor remarks give no amount or location breakdown.",
                 [component("pampanga", "Pampanga location lead", candidates=place("Pampanga"),
                            note="Pampanga is a geographic lead based on Lapid’s former governorship. "
                                 "The floor remarks did not name the province.")]),
        proposal("mark-villar", "Mark Villar", "Bypass and diversion roads", "03:56:38",
                 "Villar proposed funding bypass and diversion roads under Network Development. "
                 "The floor remarks give no amount or site list.",
                 [component("bypasses", "Bypass and diversion roads",
                            candidates=[row for row in source
                                        if row["subprogram"] == "Construction of By-Pass and Diversion Roads"],
                            note="This screen uses the printed DPWH subprogram classification.")]),
        proposal("erwin-tulfo", "Erwin Tulfo", "Infrastructure backed by local-government requests", "04:10:54",
                 "His general DPWH request gives no amount or project list. A separate floor item mentioned "
                 "₱80 million for the Women and Children’s Crisis Center in Alabang.",
                 [component("infrastructure", "General DPWH request",
                            note="The floor summary supplies no specific location, amount or title to use as a filter."),
                  component("alabang", "Alabang crisis center reference", 80_000_000,
                            candidates=[row for row in source if "CRISIS CENTER" in row["title"] and "ALABANG" in row["title"]],
                            note="The flagged DPWH line names the same facility and carries ₱105 million. "
                                 "The difference in amount and scope leaves the cross-reference unresolved.")]),
        proposal("ejercito", "JV Ejercito", "Local-government infrastructure request", "04:20:55",
                 "Ejercito discussed ₱24.7 billion in total. He proposed ₱1.9 billion from LGU requests and "
                 "separately reported including ₱22.8 billion from a ₱44.151 billion DPWH agency request. "
                 "The overlap with the flagged DPWH cohort remains unverified.",
                 [component("lgu", "LGU-requested DPWH projects", 1_900_000_000,
                            note="The floor remarks give no project schedule for this amount."),
                  component("agency", "DPWH agency submission included, as reported", 22_800_000_000,
                            note="This figure comes from the separate agency request. "
                                 "Its overlap with the flagged cohort remains unverified.")]),
        proposal("imee-marcos", "Imee Marcos", "Various infrastructure projects", "04:12:36",
                 "The Finance chair read a ₱2.606 billion DPWH request and said the supporting justifications would enter the record.",
                 [component("infrastructure", "Various DPWH projects", 2_606_000_000,
                            note="The floor summary gives no region, program split or project titles.")]),
        proposal("sotto", "Vicente Sotto III", "Infrastructure for remote barangays", "03:11:02",
                 "Sotto described a written package based on local-government requests for remote communities.",
                 [component("barangays", "Barangay infrastructure",
                            note="The remarks described agriculture, health and education facilities without named sites or amounts.")]),
        proposal("camille-villar", "Camille Villar", "Additional infrastructure funding", "04:04:51",
                 "The Finance chair noted a request for infrastructure funding.",
                 [component("infrastructure", "Various infrastructure projects",
                            note="The floor summary gives no amount, project titles or geographic split.")]),
        proposal("alan-cayetano", "Alan Peter Cayetano", "Various infrastructure projects", "04:27:21",
                 "The spoken amount and the published fact sheet disagree on the unit. "
                 "A written copy of the amendment is needed to resolve the amount.",
                 [component("infrastructure", "Various infrastructure projects",
                            note="The floor summary gives no project titles or program breakdown. "
                                 "The fact sheet interprets the amount as ₱1.8 billion.")]),
    ]

    used = {
        project for proposal_ in proposals for row in proposal_["components"]
        for project in row["candidate_ids"]
    }
    keys = ("senate_id", "title", "senate_php", "region", "office", "program", "subprogram",
            "senate_pdf_page", "senate_pdf_url")
    projects = {
        key: {column: int(by_id[key][column]) if column in {"senate_php", "senate_pdf_page"}
              else by_id[key][column] for column in keys}
        for key in sorted(used)
    }
    return {"fiscal_year": 2027, "floor_date": "2026-12-07", "senate_date": "2026-12-10",
            "cohort_count": len(source), "cohort_php": 51_231_452_540,
            "proposals": proposals, "projects": projects}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analysis_dir", type=Path, help="Folder holding the FY2027 NEP analysis CSVs")
    args = parser.parse_args()
    OUTPUT.write_text(json.dumps(build(args.analysis_dir), ensure_ascii=False, separators=(",", ":")) + "\n",
                      encoding="utf-8")
