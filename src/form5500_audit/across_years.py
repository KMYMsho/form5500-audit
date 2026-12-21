"""Cross-year opening vs. prior-closing balance roll-forward auditor for Form 5500 datasets."""
from __future__ import annotations

import csv
import datetime
from pathlib import Path
from typing import Any, Iterator

from form5500_audit.identities import (
    DEFAULT_BIG_GAP_DOLLARS,
    DEFAULT_TOLERANCE_DOLLARS,
    find_file,
    format_share,
)

DEFAULT_EXAMPLES_PER_GROUP = 10
OPENING_BLANK = "opening blank, last closing filled"
CLOSING_BLANK = "opening filled, last closing blank"
BOTH_FILLED = "both filled, disagree"

ROLL_FORWARD_FORMS: list[dict[str, str]] = [
    {
        "label": "Schedule H",
        "file": r"f_sch_h_\d{4}_[a-z]+\.csv",
        "ein": "SCH_H_EIN",
        "plan_number": "SCH_H_PN",
        "begin": "SCH_H_PLAN_YEAR_BEGIN_DATE",
        "end": "SCH_H_TAX_PRD",
        "prefix": "",
    },
    {
        "label": "Schedule I",
        "file": r"f_sch_i_\d{4}_[a-z]+\.csv",
        "ein": "SCH_I_EIN",
        "plan_number": "SCH_I_PLAN_NUM",
        "begin": "SCH_I_PLAN_YEAR_BEGIN_DATE",
        "end": "SCH_I_TAX_PRD",
        "prefix": "SMALL_",
    },
    {
        "label": "Form 5500-SF",
        "file": r"f_5500_sf_\d{4}_[a-z]+\.csv",
        "ein": "SF_SPONS_EIN",
        "plan_number": "SF_PLAN_NUM",
        "begin": "SF_PLAN_YEAR_BEGIN_DATE",
        "end": "SF_TAX_PRD",
        "prefix": "SF_",
    },
]

MEASURES: dict[str, str] = {"total assets": "TOT_ASSETS", "net assets": "NET_ASSETS"}


def parse_iso_day(text: str) -> datetime.date | None:
    try:
        return datetime.date.fromisoformat(text.strip())
    except ValueError:
        return None


def iter_form_rows(folder: Path, form: dict[str, str]) -> Iterator[dict[str, str]]:
    with open(find_file(folder, form["file"]), newline="", encoding="latin-1") as handle:
        yield from csv.DictReader(handle)


def index_closing_figures(folder: Path) -> dict[tuple[str, str, datetime.date | None], list[tuple[str, str, dict[str, str]]]]:
    by_plan_and_year_end: dict[tuple[str, str, datetime.date | None], list[tuple[str, str, dict[str, str]]]] = {}
    for form in ROLL_FORWARD_FORMS:
        for row in iter_form_rows(folder, form):
            key = (row[form["ein"]], row[form["plan_number"]], parse_iso_day(row[form["end"]]))
            figures = {name: row[f"{form['prefix']}{field}_EOY_AMT"].strip() for name, field in MEASURES.items()}
            by_plan_and_year_end.setdefault(key, []).append((form["label"], row["ACK_ID"], figures))
    return by_plan_and_year_end


def audit_across_years(
    current_dir: Path,
    prior_dir: Path,
    out_dir: Path,
    *,
    tolerance_dollars: int = DEFAULT_TOLERANCE_DOLLARS,
    big_gap_dollars: int = DEFAULT_BIG_GAP_DOLLARS,
    examples_per_group: int = DEFAULT_EXAMPLES_PER_GROUP,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    prior_index = index_closing_figures(prior_dir)

    header = [
        "form", "measure", "ack_id", "filer_ein", "plan_number", "plan_year_begin",
        "last_year_form", "last_year_ack_id", "opening", "last_closing", "gap", "kind",
    ]
    lines = [
        f"Form 5500 Cross-Year Roll-Forward Audit. Tolerance: ${tolerance_dollars}. Blank amounts read as zero.",
        "Each filing pairs with the unique prior-year filing matching (EIN, plan number) whose plan year ended the day before.",
        "Both opening and prior closing blank counts as agreement.",
        "",
    ]

    grand: dict[str, int] = {}
    shown: dict[tuple[str, str], int] = {}

    with open(out_dir / "across-years-fails.csv", "w", newline="", encoding="utf-8") as fails_handle, open(
        out_dir / "across-years-examples.csv", "w", newline="", encoding="utf-8"
    ) as examples_handle:
        fails_writer = csv.writer(fails_handle)
        examples_writer = csv.writer(examples_handle)
        fails_writer.writerow(header)
        examples_writer.writerow(header)

        for form in ROLL_FORWARD_FORMS:
            tally: dict[str, int] = {
                "rows": 0, "no begin date": 0, "no filing last year": 0, "several filings last year": 0,
                "paired": 0, "paired, other form last year": 0, "any": 0, "any_big": 0,
            }
            for name in MEASURES:
                tally.update({
                    name: 0, name + ", big": 0,
                    name + OPENING_BLANK: 0, name + CLOSING_BLANK: 0, name + BOTH_FILLED: 0,
                })

            csv_path = find_file(current_dir, form["file"])
            for row in iter_form_rows(current_dir, form):
                tally["rows"] += 1
                begin = parse_iso_day(row[form["begin"]])
                if begin is None:
                    tally["no begin date"] += 1
                    continue
                found = prior_index.get(
                    (row[form["ein"]], row[form["plan_number"]], begin - datetime.timedelta(days=1)), []
                )
                if len(found) != 1:
                    tally["several filings last year" if found else "no filing last year"] += 1
                    continue

                last_form, last_ack_id, last_figures = found[0]
                tally["paired"] += 1
                tally["paired, other form last year"] += int(last_form != form["label"])

                gaps: list[int] = []
                for name, field in MEASURES.items():
                    opening = row[f"{form['prefix']}{field}_BOY_AMT"].strip()
                    closing = last_figures[name]
                    gap = int(opening or 0) - int(closing or 0)
                    if abs(gap) <= tolerance_dollars:
                        continue
                    kind = OPENING_BLANK if not opening else CLOSING_BLANK if not closing else BOTH_FILLED
                    tally[name] += 1
                    tally[name + ", big"] += int(abs(gap) > big_gap_dollars)
                    tally[name + kind] += 1
                    gaps.append(gap)
                    record = [
                        form["label"], name, row["ACK_ID"], row[form["ein"]], row[form["plan_number"]],
                        row[form["begin"]], last_form, last_ack_id, opening, closing, gap, kind,
                    ]
                    fails_writer.writerow(record)
                    if shown.get((form["label"], name), 0) < examples_per_group:
                        shown[(form["label"], name)] = shown.get((form["label"], name), 0) + 1
                        examples_writer.writerow(record)

                tally["any"] += int(bool(gaps))
                tally["any_big"] += int(any(abs(gap) > big_gap_dollars for gap in gaps))

            lines.append(f"{form['label']} ({csv_path.name}): {tally['rows']} filings")
            lines.append(
                f"  paired with one filing last year: {tally['paired']} ({format_share(tally['paired'], tally['rows'])}); "
                f"of these, last year on another form: {tally['paired, other form last year']}"
            )
            lines.append(
                f"  not paired: no filing last year {tally['no filing last year']}, "
                f"several filings last year {tally['several filings last year']}, "
                f"unreadable begin date {tally['no begin date']}"
            )
            for name in MEASURES:
                lines.append(
                    f"  opening {name} differ from last closing: {tally[name]} of {tally['paired']} "
                    f"({format_share(tally[name], tally['paired'])}); "
                    f"gap over ${big_gap_dollars:,}: {tally[name + ', big']} "
                    f"({format_share(tally[name + ', big'], tally['paired'])}); "
                    f"{OPENING_BLANK}: {tally[name + OPENING_BLANK]}; "
                    f"{CLOSING_BLANK}: {tally[name + CLOSING_BLANK]}; "
                    f"{BOTH_FILLED}: {tally[name + BOTH_FILLED]}"
                )
            lines.append(
                f"  either measure differs: {tally['any']} ({format_share(tally['any'], tally['paired'])}); "
                f"gap over ${big_gap_dollars:,}: {tally['any_big']} ({format_share(tally['any_big'], tally['paired'])})"
            )
            lines.append("")
            for key, value in tally.items():
                grand[key] = grand.get(key, 0) + value

    lines.append(f"All three: {grand['paired']} of {grand['rows']} filings paired ({format_share(grand['paired'], grand['rows'])})")
    for name in MEASURES:
        lines.append(
            f"All three, opening {name} differ from last closing: {grand[name]} "
            f"({format_share(grand[name], grand['paired'])}); "
            f"gap over ${big_gap_dollars:,}: {grand[name + ', big']} ({format_share(grand[name + ', big'], grand['paired'])}); "
            f"{BOTH_FILLED}: {grand[name + BOTH_FILLED]}"
        )
    lines.append(
        f"All three, either measure differs: {grand['any']} ({format_share(grand['any'], grand['paired'])}); "
        f"gap over ${big_gap_dollars:,}: {grand['any_big']} ({format_share(grand['any_big'], grand['paired'])})"
    )

    report_text = "\n".join(lines) + "\n"
    (out_dir / "across-years-counts.txt").write_text(report_text, encoding="utf-8")
    return {"grand": grand, "report": report_text}
