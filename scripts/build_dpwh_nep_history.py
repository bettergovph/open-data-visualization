#!/usr/bin/env python3
"""Build the annual chart from the historical line-match exports and FY2027 stage totals."""

import argparse
import csv
from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


PREVIEW = Path(__file__).resolve().parents[1] / "static" / "nep-preview"
DBM = "https://www.dbm.gov.ph/wp-content/uploads/"
NEP_PDFS = {
    2016: "NEP2016/DetailsofDPWH.pdf",
    2017: "NEP2017/DETAILED%20ANNEX%20-%20DPWH.pdf",
    2018: "NEP2018/DETAILED%20ANNEX%20-%20DPWH.pdf",
    2019: "NEP%202019/DETAILED%20ANNEX%20-%20DPWH.pdf",
}
OLD_GAA = {
    2016: "GAA/GAA2016/UACS/Excel/DPWH.xls",
    2017: "GAA/GAA2017/TechGAAExcel/DPWH/A.xls",
    2018: "GAA/GAA2018/GAA2018.xls",
    2019: "GAA/GAA2019/TechGAA2019/DPWH/A.pdf",
}
GAA_EXTRACT = "https://budget.bettergov.ph/hgab/2027/contractors"
BICAM_PROJECTS = "https://budget.bettergov.ph/bicam/2027/dpwh?view=projects"
FIELDS = (
    "year", "scope", "end_stage", "screened_nep_lines", "screened_nep_php",
    "confirmed_funded", "increased", "unchanged", "reduced", "zeroed",
    "unresolved", "increase_php", "reduction_on_funded_lines_php",
    "reduction_on_zeroed_lines_php", "nep_source", "end_source",
)


def historical(year, source):
    nep = NEP_PDFS.get(year, f"NEP{year}/Details-of-DPWH.pdf")
    enacted = DBM + OLD_GAA[year] if year in OLD_GAA else GAA_EXTRACT
    row = {
        "year": year,
        "scope": "Locally funded lines screened",
        "end_stage": "Signed GAA",
        "nep_source": DBM + nep,
        "end_source": enacted,
    }
    if not source.exists():
        return row
    with source.open(newline="") as file:
        records = list(csv.DictReader(file))
    confirmed = [(int(r["nep_php"]), int(r["gaa_php"])) for r in records if r["gaa_php"]]
    if not records or any(nep <= 0 or gaa <= 0 for nep, gaa in confirmed):
        raise ValueError(f"Check amounts and coverage for FY{year}")
    return {
        **row,
        "screened_nep_lines": len(records),
        "screened_nep_php": sum(int(r["nep_php"]) for r in records),
        "confirmed_funded": len(confirmed),
        "increased": sum(gaa > nep for nep, gaa in confirmed),
        "unchanged": sum(gaa == nep for nep, gaa in confirmed),
        "reduced": sum(gaa < nep for nep, gaa in confirmed),
        "unresolved": len(records) - len(confirmed),
        "increase_php": sum(max(gaa - nep, 0) for nep, gaa in confirmed),
        "reduction_on_funded_lines_php": sum(max(nep - gaa, 0) for nep, gaa in confirmed),
    }


def current():
    with (PREVIEW / "dpwh-nep-retention-summary.csv").open(newline="") as source:
        bicam = next(r for r in csv.DictReader(source)
                     if r["year"] == "2027" and r["scope"] == "All matched project rows"
                     and r["stage"] == "Ratified bicam")
    return {
        "year": 2027, "scope": "All projects in the stage comparison", "end_stage": "Ratified bicam",
        "screened_nep_lines": int(bicam["nep_lines"]), "screened_nep_php": int(bicam["nep_php"]),
        "confirmed_funded": int(bicam["still_funded_lines"]),
        "increased": int(bicam["increased_lines"]), "unchanged": int(bicam["same_amount_lines"]),
        "reduced": int(bicam["reduced_lines"]), "zeroed": int(bicam["zeroed_lines"]),
        "unresolved": 0, "increase_php": int(bicam["increase_php"]),
        "reduction_on_funded_lines_php": int(bicam["reduction_on_funded_lines_php"]),
        "reduction_on_zeroed_lines_php": int(bicam["reduction_on_zeroed_lines_php"]),
        "nep_source": "https://www.dbm.gov.ph/index.php/2027/national-expenditure-program-fy-2027",
        "end_source": BICAM_PROJECTS,
    }


def render(row):
    year = row["year"]
    end_stage = escape(row["end_stage"])
    header = f'<th scope="row">FY{year}<small>{end_stage}</small></th>'
    sources = (
        f'<td><a href="{escape(row["nep_source"])}" aria-label="FY{year} NEP source">NEP</a> · '
        f'<a href="{escape(row["end_source"])}" aria-label="FY{year} {end_stage} source">'
        f'{"Bicam" if year == 2027 else "GAA"}</a></td>'
    )
    if "screened_nep_lines" not in row:
        return f'            <tr>{header}<td colspan="7">Project-line comparison pending</td>{sources}</tr>'
    rate = row["confirmed_funded"] / row["screened_nep_lines"]
    rate_text = f'{rate:.1%}' if year == 2027 else f'{int(rate * 1000) / 10:.1f}%'
    scope = "Matched comparison" if year == 2027 else "Screened local lines"
    label = rate_text if year == 2027 else f"≥{rate_text}"
    history_bar = (
        f'<td class="history-rate"><strong>{label}</strong>'
        f'<span class="history-track" aria-hidden="true"><i style="--value:{rate_text}"></i></span></td>'
    )
    baseline = (
        f'<td class="amount">{row["screened_nep_lines"]:,}'
        f'<small>{scope}</small></td>'
    )
    amounts = []
    for field in ("increased", "unchanged", "reduced", "zeroed", "unresolved"):
        value = row.get(field)
        display = f"{value:,}" if value is not None else "—"
        amounts.append(f'<td class="amount">{display}</td>')
    return f'            <tr>{header}{baseline}{history_bar}{"".join(amounts)}{sources}</tr>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matches", type=Path, help="directory with linked-YYYY.csv exports")
    args = parser.parse_args()
    rows = [historical(y, args.matches / f"linked-{y}.csv") for y in range(2016, 2027)]
    rows.append(current())

    with (PREVIEW / "dpwh-nep-retention-history.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    with ZipFile(PREVIEW / "dpwh-nep-retention-history-lines.zip", "w",
                 compression=ZIP_DEFLATED, compresslevel=8) as archive:
        for year in range(2016, 2027):
            source = args.matches / f"linked-{year}.csv"
            if source.exists():
                entry = ZipInfo(f"fy{year}-dpwh-lines.csv")
                archive.writestr(entry, source.read_bytes(), compress_type=ZIP_DEFLATED)

    page = PREVIEW / "dpwh-nep-retention.html"
    start, body = page.read_text().split("<!-- annual comparison start -->", 1)
    _, end = body.split("<!-- annual comparison end -->", 1)
    chart = "\n".join(map(render, rows))
    page.write_text(f"{start}<!-- annual comparison start -->\n{chart}\n          <!-- annual comparison end -->{end}")


if __name__ == "__main__":
    main()
