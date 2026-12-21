"""Streaming integer-exact within-filing accounting identity checks for Form 5500 (Schedule H, Schedule I, and Form 5500-SF)."""
from __future__ import annotations

import csv
from pathlib import Path
import re
from typing import Any

DEFAULT_TOLERANCE_DOLLARS = 1
DEFAULT_BIG_GAP_DOLLARS = 1000
DEFAULT_EXAMPLES_PER_IDENTITY = 10
MAIN_FORM_FILE = r"f_5500_\d{4}_[a-z]+\.csv"

TOTAL_BLANK = "total blank, parts filled"
PARTS_BLANK = "total filled, parts all blank"
BOTH_FILLED = "total and parts filled, disagree"


def _identity(name: str, total: str, plus: list[str], minus: list[str] | tuple[str, ...] = ()) -> dict[str, Any]:
    return {"name": name, "total": total, "plus": list(plus), "minus": list(minus)}


def _at_both_year_ends(
    name: str,
    total: str,
    plus: list[str],
    minus: list[str] | tuple[str, ...] = (),
    prefix: str = "",
) -> list[dict[str, Any]]:
    return [
        _identity(
            f"{name}, {when}",
            f"{prefix}{total}_{year}_AMT",
            [f"{prefix}{field}_{year}_AMT" for field in plus],
            [f"{prefix}{field}_{year}_AMT" for field in minus],
        )
        for year, when in (("BOY", "start of year"), ("EOY", "end of year"))
    ]


def _amounts(*names: str, prefix: str = "") -> list[str]:
    return [f"{prefix}{name}_AMT" for name in names]


SCHEDULE_H_ASSET_LINES = [
    "NON_INT_BEAR_CASH", "EMPLR_CONTRIB", "PARTCP_CONTRIB", "OTHER_RECEIVABLES", "INT_BEAR_CASH", "GOVT_SEC",
    "CORP_DEBT_PREFERRED", "CORP_DEBT_OTHER", "PREF_STOCK", "COMMON_STOCK", "JOINT_VENTURE", "REAL_ESTATE",
    "OTHER_LOANS", "PARTCP_LOANS", "INT_COMMON_TR", "INT_POOL_SEP_ACCT", "INT_MASTER_TR", "INT_103_12_INVST",
    "INT_REG_INVST_CO", "INS_CO_GEN_ACCT", "OTH_INVST", "EMPLR_SEC", "EMPLR_PROP", "BLDGS_USED",
]

FORMS: list[dict[str, Any]] = [
    {
        "label": "Schedule H",
        "file": r"f_sch_h_\d{4}_[a-z]+\.csv",
        "filer_id": "SCH_H_EIN",
        "plan_number": "SCH_H_PN",
        "plan_year_begin": "SCH_H_PLAN_YEAR_BEGIN_DATE",
        "identities": [
            *_at_both_year_ends("total assets = sum of asset lines", "TOT_ASSETS", SCHEDULE_H_ASSET_LINES),
            *_at_both_year_ends(
                "total liabilities = sum of liability lines",
                "TOT_LIABILITIES",
                ["BNFTS_PAYABLE", "OPRTNG_PAYABLE", "ACQUIS_INDBT", "OTHER_LIAB"],
            ),
            *_at_both_year_ends("net assets = assets - liabilities", "NET_ASSETS", ["TOT_ASSETS"], ["TOT_LIABILITIES"]),
            _identity(
                "total contributions = sum of contribution lines",
                "TOT_CONTRIB_AMT",
                _amounts("EMPLR_CONTRIB_INCOME", "PARTICIPANT_CONTRIB", "OTH_CONTRIB_RCVD", "NON_CASH_CONTRIB_BS"),
            ),
            _identity(
                "total interest = sum of interest lines",
                "TOTAL_INTEREST_AMT",
                _amounts(
                    "INT_BEAR_CASH", "INT_ON_GOVT_SEC", "INT_ON_CORP_DEBT",
                    "INT_ON_OTH_LOANS", "INT_ON_PARTCP_LOANS", "INT_ON_OTH_INVST",
                ),
            ),
            _identity(
                "total dividends = sum of dividend lines",
                "TOTAL_DIVIDENDS_AMT",
                _amounts("DIVND_PREF_STOCK", "DIVND_COMMON_STOCK", "REGISTERED_INVST"),
            ),
            _identity(
                "gain on sale of assets = proceeds - cost",
                "TOT_GAIN_LOSS_SALE_AST_AMT",
                _amounts("AGGREGATE_PROCEEDS"),
                _amounts("AGGREGATE_COSTS"),
            ),
            _identity(
                "unrealized appreciation = real estate + other",
                "TOT_UNREALZD_APPRCTN_AMT",
                _amounts("UNREALZD_APPRCTN_RE", "UNREALZD_APPRCTN_OTH"),
            ),
            _identity(
                "total income = sum of income lines",
                "TOT_INCOME_AMT",
                _amounts(
                    "TOT_CONTRIB", "TOTAL_INTEREST", "TOTAL_DIVIDENDS", "TOTAL_RENTS", "TOT_GAIN_LOSS_SALE_AST",
                    "TOT_UNREALZD_APPRCTN", "GAIN_LOSS_COM_TRUST", "GAIN_LOSS_POOL_SEP", "GAIN_LOSS_MASTER_TR",
                    "GAIN_LOSS_103_12_INVST", "GAIN_LOSS_REG_INVST", "OTHER_INCOME",
                ),
            ),
            _identity(
                "total benefit payments = sum of benefit lines",
                "TOT_DISTRIB_BNFT_AMT",
                _amounts("DISTRIB_DRT_PARTCP", "INS_CARRIER_BNFTS", "OTH_BNFT_PAYMENT"),
            ),
            _identity(
                "total administrative expenses = sum of eleven expense lines",
                "TOT_ADMIN_EXPENSES_AMT",
                _amounts(
                    "SALARIES_ALLOWANCES", "CONTRACT_ADMIN_FEES", "OTH_RECORDKEEPING_FEES", "IQPA_AUDIT_FEES",
                    "INVST_MGMT_FEES", "TRUSTEE_CUSTODIAL_FEES", "ACTUARIAL_FEES", "LEGAL_FEES",
                    "VALUATION_APPRAISAL_FEES", "OTHER_TRUSTEE_FEES_EXPENSES", "OTHER_ADMIN_FEES",
                ),
            ),
            _identity(
                "total expenses = sum of expense lines",
                "TOT_EXPENSES_AMT",
                _amounts(
                    "TOT_DISTRIB_BNFT", "TOT_CORRECTIVE_DISTRIB", "TOT_DEEMED_DISTR_PART_LNS",
                    "TOT_INT_EXPENSE", "TOT_ADMIN_EXPENSES",
                ),
            ),
            _identity("net income = income - expenses", "NET_INCOME_AMT", _amounts("TOT_INCOME"), _amounts("TOT_EXPENSES")),
            _identity(
                "roll-forward: end net assets = start net assets + net income + transfers",
                "NET_ASSETS_EOY_AMT",
                _amounts("NET_ASSETS_BOY", "NET_INCOME", "TOT_TRANSFERS_TO"),
                _amounts("TOT_TRANSFERS_FROM"),
            ),
        ],
    },
    {
        "label": "Schedule I",
        "file": r"f_sch_i_\d{4}_[a-z]+\.csv",
        "filer_id": "SCH_I_EIN",
        "plan_number": "SCH_I_PLAN_NUM",
        "plan_year_begin": "SCH_I_PLAN_YEAR_BEGIN_DATE",
        "identities": [
            *_at_both_year_ends(
                "net assets = assets - liabilities", "NET_ASSETS", ["TOT_ASSETS"], ["TOT_LIABILITIES"], prefix="SMALL_"
            ),
            _identity(
                "total income = sum of income lines",
                "SMALL_TOT_INCOME_AMT",
                _amounts(
                    "EMPLR_CONTRIB_INCOME", "PARTICIPANT_CONTRIB", "OTH_CONTRIB_RCVD",
                    "NON_CASH_CONTRIB_BS", "OTHER_INCOME",
                    prefix="SMALL_",
                ),
            ),
            _identity(
                "total expenses = sum of expense lines",
                "SMALL_TOT_EXPENSES_AMT",
                _amounts(
                    "TOT_DISTRIB_BNFT", "CORRECTIVE_DISTRIB", "DEEM_DSTRB_PARTCP_LN",
                    "ADMIN_SRVC_PROVIDERS", "OTH_EXPENSES",
                    prefix="SMALL_",
                ),
            ),
            _identity(
                "net income = income - expenses",
                "SMALL_NET_INCOME_AMT",
                ["SMALL_TOT_INCOME_AMT"],
                ["SMALL_TOT_EXPENSES_AMT"],
            ),
            _identity(
                "roll-forward: end net assets = start net assets + net income + transfers",
                "SMALL_NET_ASSETS_EOY_AMT",
                _amounts("NET_ASSETS_BOY", "NET_INCOME", "TOT_PLAN_TRANSFERS", prefix="SMALL_"),
            ),
        ],
    },
    {
        "label": "Form 5500-SF",
        "file": r"f_5500_sf_\d{4}_[a-z]+\.csv",
        "filer_id": "SF_SPONS_EIN",
        "plan_number": "SF_PLAN_NUM",
        "plan_year_begin": "SF_PLAN_YEAR_BEGIN_DATE",
        "identities": [
            *_at_both_year_ends(
                "net assets = assets - liabilities", "NET_ASSETS", ["TOT_ASSETS"], ["TOT_LIABILITIES"], prefix="SF_"
            ),
            _identity(
                "total income = sum of income lines",
                "SF_TOT_INCOME_AMT",
                _amounts(
                    "EMPLR_CONTRIB_INCOME", "PARTICIP_CONTRIB_INCOME", "OTH_CONTRIB_RCVD", "OTHER_INCOME",
                    prefix="SF_",
                ),
            ),
            _identity(
                "total expenses = sum of expense lines",
                "SF_TOT_EXPENSES_AMT",
                _amounts(
                    "TOT_DISTRIB_BNFT", "CORRECTIVE_DEEMED_DISTR", "ADMIN_SRVC_PROVIDERS", "OTH_EXPENSES",
                    prefix="SF_",
                ),
            ),
            _identity("net income = income - expenses", "SF_NET_INCOME_AMT", ["SF_TOT_INCOME_AMT"], ["SF_TOT_EXPENSES_AMT"]),
            _identity(
                "roll-forward: end net assets = start net assets + net income + transfers",
                "SF_NET_ASSETS_EOY_AMT",
                _amounts("NET_ASSETS_BOY", "NET_INCOME", "TOT_PLAN_TRANSFERS", prefix="SF_"),
            ),
        ],
    },
]


def is_blank(row: dict[str, str], field: str) -> bool:
    return not row.get(field, "").strip()


def parse_dollars(row: dict[str, str], field: str) -> int:
    text = row.get(field, "").strip()
    return int(text) if text else 0


def find_file(folder: Path, pattern: str) -> Path:
    matches = sorted(p for p in folder.iterdir() if p.is_file() and re.fullmatch(pattern, p.name.lower()))
    if len(matches) != 1:
        raise FileNotFoundError(f"Expected exactly one file matching {pattern!r} in {folder}, found {len(matches)}")
    return matches[0]


def infer_form_year(folder: Path) -> str:
    main_file = find_file(folder, MAIN_FORM_FILE)
    match = re.search(r"f_5500_(\d{4})_", main_file.name.lower())
    if not match:
        raise ValueError(f"Could not infer 4-digit form year from {main_file.name}")
    return match.group(1)


def main_form_statuses(folder: Path) -> dict[str, str]:
    with open(find_file(folder, MAIN_FORM_FILE), newline="", encoding="latin-1") as handle:
        return {row["ACK_ID"]: row.get("FILING_STATUS", "") for row in csv.DictReader(handle)}


def check_identity_row(
    row: dict[str, str],
    rule: dict[str, Any],
    tolerance_dollars: int = DEFAULT_TOLERANCE_DOLLARS,
) -> tuple[tuple[int, int, int, str] | None, bool]:
    parts = rule["plus"] + rule["minus"]
    total_blank = is_blank(row, rule["total"])
    parts_blank = all(is_blank(row, field) for field in parts)
    if total_blank and parts_blank:
        return None, False
    stated = parse_dollars(row, rule["total"])
    computed = sum(parse_dollars(row, f) for f in rule["plus"]) - sum(parse_dollars(row, f) for f in rule["minus"])
    if abs(stated - computed) <= tolerance_dollars:
        return None, True
    kind = TOTAL_BLANK if total_blank else PARTS_BLANK if parts_blank else BOTH_FILLED
    return (stated, computed, stated - computed, kind), True


def format_share(part: int, whole: int) -> str:
    return f"{100 * part / whole:.3f}%" if whole else "n/a"


def audit_identities(
    data_dir: Path,
    out_dir: Path,
    *,
    form_year: str | None = None,
    tolerance_dollars: int = DEFAULT_TOLERANCE_DOLLARS,
    big_gap_dollars: int = DEFAULT_BIG_GAP_DOLLARS,
    examples_per_identity: int = DEFAULT_EXAMPLES_PER_IDENTITY,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved_year = form_year or infer_form_year(data_dir)
    past_year = f"plan year begins before {resolved_year}"
    form_year_or_later = f"plan year begins in {resolved_year} or later"

    header = [
        "form", "identity", "ack_id", "filer_ein", "plan_number",
        "plan_year_begin", "filing_status", "stated", "computed", "gap", "kind",
    ]
    lines = [
        f"Form 5500 Within-Filing Identity Audit (form year {resolved_year}). Tolerance: ${tolerance_dollars}. Blank amounts read as zero.",
        "An identity is checked on a filing when its stated total or any component line is populated.",
        f"Columns: checked | fail | share | gap over ${big_gap_dollars:,} | {TOTAL_BLANK} | {PARTS_BLANK} | {BOTH_FILLED}",
        "",
    ]

    grand: dict[str, int] = {}
    grand_by_status: dict[str, dict[str, int]] = {}
    statuses = main_form_statuses(data_dir)

    fails_path = out_dir / "identity-fails.csv"
    with open(fails_path, "w", newline="", encoding="utf-8") as fails_handle:
        fails_writer = csv.writer(fails_handle)
        fails_writer.writerow(header)

        for form in FORMS:
            tallies = {
                rule["name"]: {
                    "checked": 0, "fails": 0, "big": 0,
                    TOTAL_BLANK: 0, PARTS_BLANK: 0, BOTH_FILLED: 0,
                }
                for rule in form["identities"]
            }
            filings: dict[str, int] = {
                "rows": 0, "any": 0, "any_big": 0, "any_both_filled": 0, "any_both_filled_big": 0,
                past_year: 0, past_year + ", fails": 0,
                form_year_or_later: 0, form_year_or_later + ", fails": 0,
            }
            by_status: dict[str, dict[str, int]] = {}
            csv_path = find_file(data_dir, form["file"])

            with open(csv_path, newline="", encoding="latin-1") as handle:
                for row in csv.DictReader(handle):
                    filings["rows"] += 1
                    plan_year_begin = row.get(form["plan_year_begin"], "").strip()
                    period = past_year if plan_year_begin[:4] < resolved_year else form_year_or_later
                    filings[period] += 1
                    status = row.get("FILING_STATUS") or statuses.get(row["ACK_ID"], "no main-form row")
                    by_status.setdefault(status, {"rows": 0, "fails": 0})["rows"] += 1

                    found: list[tuple[int, str]] = []
                    for rule in form["identities"]:
                        result, checked = check_identity_row(row, rule, tolerance_dollars=tolerance_dollars)
                        tally = tallies[rule["name"]]
                        tally["checked"] += int(checked)
                        if result:
                            stated, computed, gap, kind = result
                            tally["fails"] += 1
                            tally["big"] += int(abs(gap) > big_gap_dollars)
                            tally[kind] += 1
                            found.append((gap, kind))
                            fails_writer.writerow([
                                form["label"], rule["name"], row["ACK_ID"], row.get(form["filer_id"], ""),
                                row.get(form["plan_number"], ""), plan_year_begin, status,
                                stated, computed, gap, kind,
                            ])

                    if found:
                        filings["any"] += 1
                        filings[period + ", fails"] += 1
                        by_status[status]["fails"] += 1
                        filings["any_big"] += int(any(abs(gap) > big_gap_dollars for gap, _ in found))
                        filled = [gap for gap, kind in found if kind == BOTH_FILLED]
                        filings["any_both_filled"] += int(bool(filled))
                        filings["any_both_filled_big"] += int(any(abs(gap) > big_gap_dollars for gap in filled))

            lines.append(f"{form['label']} ({csv_path.name}): {filings['rows']} filings")
            for name, t in tallies.items():
                lines.append(
                    f"  {name}: {t['checked']} | {t['fails']} | {format_share(t['fails'], t['checked'])} | "
                    f"{t['big']} | {t[TOTAL_BLANK]} | {t[PARTS_BLANK]} | {t[BOTH_FILLED]}"
                )
            lines.append(
                f"  filings failing at least one identity: {filings['any']} ({format_share(filings['any'], filings['rows'])}); "
                f"with a gap over ${big_gap_dollars:,}: {filings['any_big']} ({format_share(filings['any_big'], filings['rows'])})"
            )
            lines.append(
                f"  both total and parts filled: {filings['any_both_filled']} "
                f"({format_share(filings['any_both_filled'], filings['rows'])}); "
                f"gap over ${big_gap_dollars:,}: {filings['any_both_filled_big']} "
                f"({format_share(filings['any_both_filled_big'], filings['rows'])})"
            )
            for period in (form_year_or_later, past_year):
                lines.append(
                    f"  {period}: {filings[period + ', fails']} of {filings[period]} filings fail "
                    f"({format_share(filings[period + ', fails'], filings[period])})"
                )
            for status, t in sorted(by_status.items()):
                lines.append(
                    f"  filing status {status}: {t['fails']} of {t['rows']} filings fail "
                    f"({format_share(t['fails'], t['rows'])})"
                )
                agg = grand_by_status.setdefault(status, {"rows": 0, "fails": 0})
                agg["rows"] += t["rows"]
                agg["fails"] += t["fails"]
            lines.append("")
            for key, value in filings.items():
                grand[key] = grand.get(key, 0) + value

    lines.append(
        f"All three: {grand['any']} of {grand['rows']} filings fail at least one identity "
        f"({format_share(grand['any'], grand['rows'])}); "
        f"with a gap over ${big_gap_dollars:,}: {grand['any_big']} ({format_share(grand['any_big'], grand['rows'])})"
    )
    lines.append(
        f"All three, both total and parts filled: {grand['any_both_filled']} "
        f"({format_share(grand['any_both_filled'], grand['rows'])}); "
        f"gap over ${big_gap_dollars:,}: {grand['any_both_filled_big']} "
        f"({format_share(grand['any_both_filled_big'], grand['rows'])})"
    )
    for period in (form_year_or_later, past_year):
        lines.append(
            f"All three, {period}: {grand[period + ', fails']} of {grand[period]} filings fail "
            f"({format_share(grand[period + ', fails'], grand[period])})"
        )
    for status, t in sorted(grand_by_status.items()):
        lines.append(
            f"All three, filing status {status}: {t['fails']} of {t['rows']} filings fail "
            f"({format_share(t['fails'], t['rows'])})"
        )

    report_text = "\n".join(lines) + "\n"
    (out_dir / "identity-counts.txt").write_text(report_text, encoding="utf-8")

    shown: dict[tuple[str, str], int] = {}
    with open(fails_path, newline="", encoding="utf-8") as fails_handle, open(
        out_dir / "identity-examples.csv", "w", newline="", encoding="utf-8"
    ) as examples_handle:
        examples_writer = csv.writer(examples_handle)
        examples_writer.writerow(header)
        for row in csv.DictReader(fails_handle):
            key = (row["form"], row["identity"])
            if shown.get(key, 0) < examples_per_identity:
                shown[key] = shown.get(key, 0) + 1
                examples_writer.writerow([row[name] for name in header])

    return {
        "form_year": resolved_year,
        "grand": grand,
        "by_status": grand_by_status,
        "report": report_text,
    }
