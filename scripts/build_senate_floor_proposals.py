"""Build the FY2027 Senate floor proposal explorer from the saved NEP analysis CSVs."""

import argparse
import csv
import json
from pathlib import Path
import re
import unicodedata

OUTPUT = Path(__file__).resolve().parents[1] / "static/nep-preview/senate-floor-proposals.json"
VIDEO = "https://www.youtube.com/watch?v=J-8Eyf5XKNQ"
REGISTER = "https://laging.pasulong.cc/budget-2027/data/senate_amendments_s28.csv"
REGISTER_PAGES = "https://laging.pasulong.cc/budget-2027/senators/"
ROAD_TITLE = re.compile(r"\b(?:road|roads|rd|highway|bridge|paving|chainage|sta)\b", re.I)


def build(directory, register_path):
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

    with register_path.open(encoding="utf-8-sig", newline="") as stream:
        register = list(csv.DictReader(stream))
    assert len(register) == len({row["id"] for row in register}) == 307
    proposals = expand_register(proposals, register, source, component, proposal)
    keys = ("senate_id", "title", "senate_php", "region", "office", "program", "subprogram",
            "senate_pdf_page", "senate_pdf_url")
    projects = {
        key: {column: int(by_id[key][column]) if column in {"senate_php", "senate_pdf_page"}
              else by_id[key][column] for column in keys}
        for key in sorted(by_id)
    }
    return {"fiscal_year": 2027, "floor_date": "2026-12-07", "senate_date": "2026-12-10",
            "cohort_count": len(source), "cohort_php": 51_231_452_540,
            "register_count": len(register), "register_url": REGISTER,
            "proposals": proposals, "projects": projects}

SENATORS = {
    'Sherwin "Win" Gatchalian': ("gatchalian", "gatchalian-sherwin"),
    "Raffy Tulfo": ("raffy-tulfo", "tulfo-raffy"),
    "Migz Zubiri": ("zubiri", "zubiri-migz"),
    "Chiz Escudero": ("escudero", "escudero-chiz"),
    "Joel Villanueva": ("villanueva", "villanueva-joel"),
    "Lito Lapid": ("lapid", "lapid-lito"),
    "Mark Villar": ("mark-villar", "villar-mark"),
    "Erwin Tulfo": ("erwin-tulfo", "tulfo-erwin"),
    "JV Ejercito": ("ejercito", "ejercito-jv"),
    "Imee Marcos": ("imee-marcos", "marcos-imee"),
    "Tito Sotto III": ("sotto", "sotto-tito"),
    "Camille Villar": ("camille-villar", "villar-camille"),
    "Alan Peter Cayetano": ("alan-cayetano", "cayetano-alan-peter"),
    "Pia Cayetano": ("pia-cayetano", "cayetano-pia"),
    'Panfilo "Ping" Lacson': ("lacson", "lacson-panfilo"),
    "Bam Aquino": ("bam-aquino", "aquino-bam"),
    "Kiko Pangilinan": ("pangilinan", "pangilinan-kiko"),
    "Loren Legarda": ("legarda", "legarda-loren"),
    "Robin Padilla": ("padilla", "padilla-robin"),
    "Risa Hontiveros": ("hontiveros", "hontiveros-risa"),
    "Bong Go": ("bong-go", "go-bong"),
    "Jinggoy Estrada": ("estrada", "estrada-jinggoy"),
}

REGISTER_LINKS = {
    "96": ("network", "Program and location"),
    "97": ("convergence", "Program and location"),
    "98": ("flood", "Program and location"),
    "102": ("bukidnon", "Floor-named area"),
    "151": ("barangays", "No usable project criteria"),
    "218": ("bypasses", "Floor-named program"),
    "222": ("pampanga", "Location lead"),
    "229": ("sorsogon", "Location lead"),
    "237": ("infrastructure", "No usable project criteria"),
    "253": ("alabang", "Related facility"),
    "255": ("infrastructure", "No usable project criteria"),
    "261": ("infrastructure", "Amount only"),
    "271": ("region-ii", "Floor-named region and amount"),
    "272": ("region-iv-a", "Floor-named region and amount"),
    "273": ("region-i", "Floor-named region and amount"),
    "290": ("lgu", "Amount only"),
    "304": ("infrastructure", "Amount disputed"),
}

CRISIS_CENTERS = r"\bwom[ae]n\b.*\bcrisis center\b"
TITLE_LINKS = {
    "107": ("bukidnon state university", "Related institution",
            "The university is named on the floor and in these two DPWH titles. "
            "The floor request was for the university’s own budget, and its scope and amount differ."),
    "204": (r"\bclassrooms?\b", "Related facility type",
            "The DPWH title explicitly mentions classrooms. Go’s request was under DepEd and did not name the school."),
    "210": (r"\bevacuation center\b", "Related facility type",
            "These DPWH lines mention evacuation centers. Go’s request named a separate DILG program and no project sites."),
    "217": (CRISIS_CENTERS, "Related facility type",
            "The flagged DPWH titles mention women’s crisis centers. Villar’s DSWD request gives no location."),
    "236": (CRISIS_CENTERS, "Related facility type",
            "The flagged DPWH titles mention women’s crisis centers. The DSWD floor item gives no project location."),
    "248": (CRISIS_CENTERS, "Related facility type",
            "The flagged titles mention women’s crisis centers. The DSWD request gives no project location."),
    "280": (r"\bup-pgh\b|\bphilippine general hospital\b", "Related institution",
            "Both records mention PGH. The flagged line is building rehabilitation, and the floor item concerns "
            "a broader UP package including PGH clinical services."),
}

SPECIFIC_NOTES = {
    "6": ("Outside cohort", "This is a proposed DPWH reduction. The cohort covers Senate additions."),
    "7": ("Outside cohort", "This is a proposed DPWH reduction. The cohort covers Senate additions."),
    "38": ("Outside cohort", "The floor described restoring an existing foreign-assisted bridge line. "
           "Neither the bridge title nor a matching flagged addition appears in this cohort."),
    "39": ("Outside cohort", "The floor described restoring an existing foreign-assisted road line. "
           "Neither the project title nor a matching flagged addition appears in this cohort."),
    "100": ("Outside cohort", "The floor remarks describe earlier committee cuts. The cohort covers new Senate additions."),
    "105": ("No title match", "The hospital in Maramag is named precisely. No flagged DPWH title identifies that hospital."),
    "106": ("No title match", "No flagged DPWH title identifies the Northern Mindanao Medical Center project."),
    "108": ("No title match", "No flagged DPWH title identifies Central Mindanao University."),
    "109": ("No title match", "No flagged DPWH title identifies the requested UP Los Baños facilities."),
    "162": ("No title match", "The flagged titles in the named places do not identify the proposed classrooms."),
    "163": ("No title match", "A San Narciso, Zambales municipal building appears in the cohort. "
            "The floor request named a health center there."),
    "209": ("No title match", "No flagged DPWH project names Mati Airport."),
    "226": ("Different appropriation", "This is the separate Sorsogon local-government assistance proposal. "
            "See the DPWH request for the geographic comparison."),
    "245": ("No title match", "A road in Del Carmen appears in the cohort. The floor item was for a Bahay Pag-asa facility."),
    "249": ("Different appropriation", "The named ₱80 million Santa Maria hospital proposal can be traced in the "
            "health-facility annex, outside the 1,062 flagged DPWH projects."),
    "250": ("Different appropriation", "This is a Department of Agriculture farm-to-market road request. "
            "No flagged DPWH title names that road. The timed floor transcript gives ₱50 million, "
            "while the register CSV lists ₱80 million."),
    "251": ("Different appropriation", "This is a Department of Agriculture farm-to-market road request. "
            "No flagged DPWH title names that road."),
    "252": ("No title match", "No flagged DPWH title identifies the home for the elderly in Argao."),
    "254": ("Different appropriation", "This is a National Irrigation Administration item. "
            "No flagged DPWH title identifies the Santa Rita site."),
    "299": ("Different appropriation", "This is a National Irrigation Administration dam request. "
            "No flagged DPWH title identifies Upper Gumain Dam."),
    "307": ("Not considered", "The register notes that the submitted amendments were not considered. "
            "It supplies no line items for comparison."),
}


def chart_amounts(floor_rows):
    """Sum stated line items without counting package totals twice."""
    scopes = {
        "dpwh_increase": {"increase"},
        "dpwh_with_restorations": {"increase", "restore"},
    }
    result = {}
    for key, actions in scopes.items():
        relevant = [
            row for row in floor_rows
            if row["action"] in actions
            and row["counts_in_totals"] != "no (rollup)"
            and (row["agency"] == "DPWH" or row["id"] in {"151", "222"})
        ]
        amounts = []
        unresolved = 0
        disputed = False
        for row in relevant:
            if row["id"] == "304":
                disputed = True
                unresolved += 1
            elif not row["amount_php"]:
                unresolved += 1
            elif row["counts_in_totals"] == "yes":
                amounts.append(int(row["amount_php"]))
        result[key] = {"php": sum(amounts) if amounts else None,
                       "items": len(relevant), "unresolved": unresolved, "disputed": disputed}
    return result


def expand_register(proposals, register, source, component, proposal):
    def video(time):
        return VIDEO + "&t=" + str(sum(int(v) * 60**i for i, v in enumerate(reversed(time.split(":"))))) + "s"

    def plain(text):
        return "".join(char for char in unicodedata.normalize("NFKD", text.casefold())
                       if not unicodedata.combining(char))

    existing = {row["id"]: row for row in proposals}
    grouped = {name: [] for name in SENATORS}
    for row in register:
        grouped[row["senator"]].append(row)

    expanded = []
    for name, (slug, source_slug) in SENATORS.items():
        floor_rows = grouped[name]
        assert floor_rows
        first = floor_rows[0]
        record = existing.get(slug)
        if record:
            original = {row["id"]: row for row in record["components"]}
        else:
            record = proposal(slug, name, "Floor proposals", first["time"],
                              "The floor items are listed below. Candidate links use only the flagged DPWH list.", [])
            original = {}

        reviewed = []
        for floor in floor_rows:
            floor_id = floor["id"]
            amount = int(floor["amount_php"]) if floor["amount_php"] and floor_id != "307" else None
            floor_time = floor["time"]
            if floor_id == "250":
                amount, floor_time = 50_000_000, "04:09:58"
            if floor_id in REGISTER_LINKS:
                component_id, signal = REGISTER_LINKS[floor_id]
                row = original.pop(component_id)
            elif floor_id in TITLE_LINKS:
                phrase, signal, note = TITLE_LINKS[floor_id]
                row = component("amendment-" + floor_id, floor["item"], amount, note=note,
                                candidates=[row for row in source if re.search(phrase, plain(row["title"]))])
            else:
                signal, note = SPECIFIC_NOTES.get(floor_id, (
                    "Outside cohort",
                    "The register does not identify a project or a usable filter in the flagged DPWH list for this item.",
                ))
                row = component("amendment-" + floor_id, floor["item"], amount, note=note)
            row.update(agency=floor["agency"], action=floor["action"], floor_url=video(floor_time),
                       floor_time=floor_time, signal=signal, register_id=floor_id)
            reviewed.append(row)

        for row in original.values():
            if slug == "villanueva":
                row.update(agency="DPWH", action="Increase", signal="Floor-named region",
                           floor_url=record["floor_url"], floor_time=record["floor_time"])
            elif slug == "zubiri":
                row.update(agency="DPWH", action="Increase", signal="Floor-named area",
                           floor_url=record["floor_url"], floor_time=record["floor_time"])
            elif slug == "ejercito":
                row.update(agency="DPWH", action="Agency submission", signal="Amount only",
                           floor_url=record["floor_url"], floor_time=record["floor_time"])
            else:
                raise ValueError(f"Unmapped component for {slug}: {row['id']}")
            row["register_id"] = None
            reviewed.append(row)
        featured = {row["id"] for row in existing.get(slug, {}).get("components", [])}
        reviewed.sort(key=lambda row: row["id"] not in featured)
        record["components"] = reviewed
        record["register_url"] = REGISTER_PAGES + source_slug + ".html"
        record["register_count"] = len(floor_rows)
        record["charted_amounts"] = chart_amounts(floor_rows)
        supplemental_dpwh = [row for row in reviewed
                             if row["register_id"] is None and row["agency"] == "DPWH"
                             and row["action"] == "Increase"]
        if supplemental_dpwh and all(row["agency"] != "DPWH" for row in floor_rows):
            # Villanueva described one proposal spanning several regions.
            for chart in record["charted_amounts"].values():
                chart["items"] += 1
                chart["unresolved"] += 1
        expanded.append(record)
    assert sum(row["register_count"] for row in expanded) == len(register)
    return expanded


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analysis_dir", type=Path, help="Folder holding the FY2027 NEP analysis CSVs")
    parser.add_argument("floor_register", type=Path, help=f"CSV from {REGISTER}")
    args = parser.parse_args()
    OUTPUT.write_text(json.dumps(build(args.analysis_dir, args.floor_register), ensure_ascii=False, separators=(",", ":")) + "\n",
                      encoding="utf-8")
