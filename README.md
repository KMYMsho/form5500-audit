# form5500-audit

[![CI](https://github.com/KMYMsho/form5500-audit/actions/workflows/ci.yml/badge.svg)](https://github.com/KMYMsho/form5500-audit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)

A zero-dependency, streaming Python auditor that checks **29 within-filing accounting identities** and **cross-year opening/closing asset roll-forwards** across US Department of Labor (EBSA) Form 5500 public retirement-plan datasets using exact integer arithmetic.

## Key Empirical Findings (2024 & 2023 DOL EBSA Datasets)

Run across the complete 2024 (`Latest` and `All`) and 2023 (`Latest`) public Form 5500 CSV releases (tolerance: `$1`, blank amounts treated as `0`; see [`DATA_SOURCES.md`](DATA_SOURCES.md) for archive URLs and SHA-256 checksums):

| Audit Scope | Filings Checked | Discrepancies (`>$1`) | Share | Gap `>$1,000` | Key Takeaway |
|---|---:|---:|---:|---:|---|
| **2024 Latest — Within-Filing (29 identities)** | 949,472 | 307 | 0.032% | 167 | EFAST2 enforces current-year sums (`0.013%` fail); late pre-2024 plan years fail ~200x more often (`2.557%`) |
| **2024 All — Within-Filing (incl. error/stopped)** | 979,933 | 853 | 0.087% | 625 | `FILING_ERROR` records fail `6.602%` (vs. `0.036%` for `FILING_RECEIVED`) |
| **2023 → 2024 Cross-Year Roll-Forward** | 820,274 paired | 4,940 | 0.602% | 3,547 | Opening balances diverge from prior-year closing balances ~19x more often than within-filing sums fail |

**Manual PDF Verification (60 filings checked against public EFAST2 PDFs):**
- **30 within-filing flags checked:** 30/30 real mismatches between stated totals and component lines on the source PDF (0 false alarms; CSV extraction faithful).
- **30 cross-year pairs checked (60 PDFs):** 30/30 real opening-vs-closing disagreements — 10 plain reporting errors on the page (e.g., `$0` opening balance, dropped liability, transposed digits), 3 documented accounting-basis changes in attached audits, and 17 small-plan filings without attached audits to distinguish error from restatement.

## 30-Second Quickstart (Synthetic Fixtures)

Requires Python 3.11+ with zero external dependencies.

```bash
# Install locally (or run directly with PYTHONPATH=src python3 -m form5500_audit ...)
pip install --no-deps .

# 1. Run 29 within-filing accounting identity checks on synthetic 2024 fixtures
form5500-audit identities examples/synthetic_2024 out/identities

# 2. Run cross-year opening vs. prior-closing roll-forward checks
form5500-audit across-years examples/synthetic_2024 examples/synthetic_2023 out/across-years
```

Each command prints a human-readable summary and writes three artifacts to `<out_dir>`:
- `*-counts.txt` — breakdown by form, identity, plan-year cohort, and filing status
- `*-fails.csv` — every discrepancy exceeding `--tolerance`
- `*-examples.csv` — capped sample (default 10 per identity/group) for rapid review

## Reproducing on Full DOL EBSA Datasets

1. Download and unzip the 4 FOIA ZIP archives for a plan year (`F_5500`, `F_SCH_H`, `F_SCH_I`, `F_5500_SF`) from [`DATA_SOURCES.md`](DATA_SOURCES.md) into `data/2024-latest/` (and `data/2023-latest/` for cross-year checks).
2. Run:
   ```bash
   form5500-audit identities data/2024-latest out/2024-latest
   form5500-audit across-years data/2024-latest data/2023-latest out/2023-to-2024
   ```

## What Is Checked (29 Identities)

- **Schedule H (17 identities):** BOY/EOY total assets (24 lines), BOY/EOY total liabilities (4 lines), BOY/EOY net assets (`assets - liabilities`), total contributions, total interest, total dividends, gain/loss on asset sales, unrealized appreciation, total income (12 lines), total benefit payments, total administrative expenses (11 lines), total expenses, net income (`income - expenses`), and net-asset roll-forward (`EOY = BOY + net income + transfers in - transfers out`).
- **Schedule I (6 identities):** BOY/EOY net assets, total income, total expenses, net income, and net-asset roll-forward.
- **Form 5500-SF (6 identities):** BOY/EOY net assets, total income, total expenses, net income, and net-asset roll-forward.
- **Cross-Year Roll-Forward:** Pairs each filing with the unique prior-year filing matching `(EIN, plan_number)` whose plan year ended exactly one day before the current plan year began (including cross-form transitions such as Schedule I → Form 5500-SF), comparing opening `TOT_ASSETS_BOY_AMT` and `NET_ASSETS_BOY_AMT` against prior closing `*_EOY_AMT`.

## CLI Options

```text
form5500-audit identities <data_dir> <out_dir> [--form-year YYYY] [--tolerance 1] [--big-gap 1000] [--quiet]
form5500-audit across-years <current_dir> <prior_dir> <out_dir> [--tolerance 1] [--big-gap 1000] [--quiet]
```

## Architecture

```text
src/form5500_audit/
├── __init__.py       Public package exports
├── __main__.py       Unified CLI (identities, across-years)
├── identities.py     Streaming integer-exact within-filing checks (29 rules)
└── across_years.py   Cross-year (EIN, plan_number, date-1) roll-forward checks
```

- **Exact integer arithmetic:** All amounts are parsed as Python `int` (zero floating-point error).
- **Streaming memory footprint:** Within-filing checks stream CSV rows in O(1) memory per schedule; cross-year checks index only `(EIN, plan_number, tax_period_end) -> (BOY/EOY balances)` for the prior year.
- **Zero network / offline by design:** See [`SECURITY.md`](SECURITY.md).

## Running Tests

```bash
PYTHONPATH=src python3 -B -m unittest discover -s tests -t . -v
```

## Limitations

- Blank dollar fields are read as `0`; rows where both stated total and all component lines are blank are skipped rather than counted as checked.
- A `$1` default tolerance absorbs whole-dollar rounding on printed schedules.
- Cross-year mismatches are arithmetic discrepancies in published records, not automatic evidence of error—mergers, restatements, or accounting-basis changes (cash vs. accrual) can produce legitimate opening differences.

## License

MIT — see [`LICENSE`](LICENSE).
