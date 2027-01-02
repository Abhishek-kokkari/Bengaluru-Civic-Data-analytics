# Bengaluru Civic Data Analytics — Real-World Data Cleaning Pipeline

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B%20(Tested%203.14)-0F2942?logo=python&logoColor=white)](requirements.txt)
[![Pipeline Validation](https://img.shields.io/badge/Pipeline%20Validation-10%2F10%20PASSED-15803D)](reports/after/validation_summary.csv)
[![Automated Tests](https://img.shields.io/badge/Pytest%20Suite-7%2F7%20PASSED-0F766E)](tests/)
[![Reproducibility](https://img.shields.io/badge/Reproducibility-SHA--256%20Verified-1E3A5F)](reports/final_project_audit.md)

A production-style, reproducible Python data engineering and quality assurance pipeline that transforms raw **Bengaluru civic grievance records (`16,071 × 17`)** into an analysis-ready dataset (`16,038 × 21`) with full audit logging, deterministic ID-based lookup recovery, automated validation, static/interactive visualizations, and an HTML data quality dashboard.

---

## 1. Project Overview

Real-world municipal datasets are rarely clean enough for immediate dashboarding or modeling. This project delivers an end-to-end, configuration-driven data cleaning pipeline (`python main.py`) supported by modular Python packages (`src/`), five analytical Jupyter notebooks (`notebooks/`), an automated `pytest` suite (`tests/`), and transparent before/after audit reporting (`reports/`).

**Headline Outcomes:**
- **99.79% Data Retention:** `16,038` clean records retained from `16,071` raw rows (`33` exact duplicates archived to `rejected_records.csv`).
- **4,090 Values Standardized or Recovered:** `150` deterministic ID-lookup recoveries + `3,324` canonical taxonomy standardizations + `616` explicit `'Unknown'` agency labels.
- **Zero Data Fabrication:** `7,779` non-critical/unrecoverable missing cells (`7,163` optional `address` + `616` `civic_agency_id`) intentionally preserved as `NaN`/`<NA>` rather than guessed.
- **100% Verified & Reproducible:** `10 / 10` pipeline validation checks passed, `7 / 7` `pytest` tests passed, and identical SHA-256 checksums confirmed across consecutive executions.

---

## 2. Problem Statement

The raw Bengaluru civic complaints extract suffers from multiple silent quality defects that corrupt ward-level, agency-level, and time-series analytics:

1. **Encoding Failures:** Windows-1252 (`cp1252`) smart-quote bytes (`0x92`) cause strict UTF-8 readers to crash with `UnicodeDecodeError`.
2. **Literal Null Strings:** `8,581` missing cells are stored as literal `'NULL'` text tokens, inflating category counts and bypassing standard `isna()` checks.
3. **Mixed Timestamp Conventions:** `created_at` mixes hyphenated (`6,405` `M-D-YYYY`) and slash-delimited (`9,666` `M/D/YYYY`) strings, risking silent month/day swaps.
4. **Duplicate & Near-Duplicate Submissions:** `33` exact duplicate rows inflate complaint volumes, while `62` legitimate lifecycle updates (e.g., *Resolved* vs. *Re-opened*) share identical timestamps and descriptions.
5. **Fragmented Taxonomy & Whitespace Noise:** Full agency names (e.g., *Bruhat Bengaluru Mahanagara Palike* vs. *BBMP*), synonymous categories (*Street lighting* vs. *Streetlights*), typos (*Sewarage*, *Reparing*), non-breaking spaces (`\xa0`), and missing lookup titles fragment aggregations.

---

## 3. Project Objectives

- **Read-Only Raw Ingestion:** Auto-detect file encoding (`cp1252`), validate the 17-column input schema, and leave the raw CSV unmodified (`SHA-256` verified).
- **Scalable Storage & Streaming:** Support chunked CSV reading for larger extracts and Apache Parquet serialization for intermediate and final datasets.
- **Systematic Before/After Profiling:** Quantify missingness, duplicates, schema types, and category distributions before and after cleaning.
- **Justified, Non-Destructive Cleaning:** Recover missing titles only via verified 1-to-1 ID lookups, archive exact duplicates with reasons, and flag anomalies (`is_near_duplicate`, `is_comment_outlier`, `is_address_missing`, `is_suspect_text`) instead of silently dropping valid complaints.
- **Deterministic Reconciliation:** Enforce `Original rows (16,071) = Retained rows (16,038) + Rejected rows (33)`.
- **Single-Command Execution & Verification:** Generate all cleaned outputs, charts, audit logs, and HTML reports via `python main.py`, backed by `10 / 10` validation checks and `7 / 7` automated tests.

---

## 4. Dataset Description

- **Temporal Coverage:** `2019-01-01 06:33:00` to `2022-07-31 20:08:00`
- **Geographic & Administrative Coverage:** `198` Bengaluru wards (`lat` `12.7123`–`13.1828`, `lon` `77.4309`–`77.8094`) and `10` named civic agencies (`BBMP`, `BTP`, `BWSSB`, `KSPCB`, `BESCOM`, `BCP`, `BMTC`, `KSFES`, `KSRTC`, `BDA`) plus `Unknown`.
- **Raw Dimensions:** `16,071` rows × `17` columns (`8,361,680` bytes / `7.97 MB`, `cp1252` encoded).
- **Cleaned Dimensions:** `16,038` rows × `21` columns (`17` base columns + `4` non-destructive quality flags).

| Column Group | Columns | Notes |
|---|---|---|
| **Timestamp** | `created_at` | Parsed to `datetime64[us]` (`YYYY-MM-DD HH:MM:SS` in CSV) |
| **Identifiers** | `ward_id`, `category_id`, `sub_category_id`, `civic_agency_id` | Cast to nullable `Int64` *(no unique `complaint_id` exists in source)* |
| **Categorical Labels** | `ward_title`, `category_title`, `sub_category_title`, `civic_agency_title`, `complaint_status_title` | Standardized via verified lookups and `config.yaml` maps |
| **Numeric / Spatial** | `latitude`, `longitude`, `comment_count` | Validated within Bengaluru bounds and `comment_count >= 0` |
| **Free Text** | `title`, `description`, `location`, `address` | Normalized spacing/NBSP; optional `address` nulls preserved |
| **Quality Flags (+4)** | `is_near_duplicate`, `is_comment_outlier`, `is_address_missing`, `is_suspect_text` | Non-destructive boolean indicators added by pipeline |

### Privacy & Local Dataset Setup

To avoid publishing large or sensitive citizen records to GitHub, `.gitignore` excludes `data/raw/*.csv`, `data/interim/*.parquet`, `data/cleaned/*.csv`, `data/cleaned/*.parquet`, and `data/rejected/*.csv` while keeping `.gitkeep` directory placeholders.

To run the pipeline locally, place the Bengaluru civic complaints CSV (`cp1252` or UTF-8 matching the 17 expected columns in `config.yaml`) at `data/raw/civic_complaints.csv` (or update `paths.raw_data` in `config.yaml`).

---

## 5. Technology Stack

| Layer | Technologies | Purpose |
|---|---|---|
| **Language** | Python 3.11+ (tested on `3.14.3`) | Core pipeline orchestration and modular engineering |
| **Data Processing** | `pandas`, `numpy`, `pyarrow`, `duckdb` | Tabular cleaning, nullable typing, Parquet I/O, analytical profiling |
| **Configuration** | `pyyaml` (`config.yaml`) | Externalized paths, schema rules, bounds, and taxonomy mappings |
| **Visualization & Reporting** | `matplotlib`, `seaborn`, `plotly` | Static PNG charts, interactive HTML charts, HTML dashboard |
| **Notebooks & Testing** | `jupyter`, `nbformat`, `ipykernel`, `pytest` | Exploratory/validation notebooks and automated unit/integration tests |

---

## 6. Project Architecture

![Bengaluru Civic Data Analytics Pipeline Architecture](docs/project_architecture.png)

<details>
<summary>Mermaid Architecture Source (click to expand)</summary>

```mermaid
flowchart LR
    CFG["config.yaml & src/config.py"] -.-> DL & PR & CL & VL
    TST["tests/ (pytest: 7/7 PASSED)"] -.-> CL & VL

    RAW["Raw Dataset<br/>data/raw/civic_complaints.csv<br/>16,071 x 17 (cp1252)"] --> DL["Data Loading<br/>src/data_loader.py"]
    DL --> PR["Data Profiling<br/>src/profiling.py<br/>reports/before/*.csv"]
    PR --> CL["Data Cleaning<br/>src/cleaning.py + cleaning_logger.py"]
    CL --> INT["Intermediate Parquet<br/>data/interim/intermediate_processed_data.parquet"]
    CL --> REJ["Rejected Records<br/>data/rejected/rejected_records.csv (33 rows)"]
    CL --> LOG["Audit Trail<br/>reports/cleaning_log.csv (27 entries)"]
    CL --> VL["Data Validation<br/>src/validation.py (10/10 PASSED)"]
    VL --> OUT["Cleaned Dataset<br/>data/cleaned/cleaned_complaints.{csv,parquet}<br/>16,038 x 21"]
    OUT --> REP["Reports & Visualizations<br/>src/reporting.py + src/visualization.py<br/>HTML Dashboard, 7 PNGs, 2 Interactive HTMLs"]
```

</details>

---

## 7. Data Cleaning Workflow

![Data Cleaning and Validation Workflow](docs/data_cleaning_workflow.png)

<details>
<summary>Mermaid Workflow Source (click to expand)</summary>

```mermaid
flowchart TD
    S1["1. Dataset Loading & Encoding<br/>load_raw_dataset() -> cp1252, 17 cols, 16,071 rows"] --> S2["2. Missing-Value Normalization<br/>normalize_missing_tokens() -> 8,581 'NULL' tokens to NaN"]
    S2 --> S3["3. Duplicate Detection<br/>remove_exact_duplicates() -> 33 exact dups archived, 16,038 left"]
    S3 --> S4["4. Text Normalization & ID Lookup Recovery<br/>normalize_text_columns() + recover_missing_titles_from_ids() -> 150 recovered"]
    S4 --> S5["5. Category & Agency Standardization<br/>standardize_categories_and_agencies() -> 3,324 mapped + 616 'Unknown' + Parquet snapshot"]
    S5 --> S6["6. Date Standardization<br/>standardize_dates_and_reject_invalid() -> dayfirst=False, 0 inversions"]
    S6 --> S7["7. Type Conversion, Bounds & Quality Flags<br/>convert_and_validate_types_and_bounds() + flag_quality_indicators()"]
    S7 --> S8["8. Validation & Export<br/>validate_cleaned_dataset() (10/10 PASS) -> CSV, Parquet, HTML, PNGs"]
```

</details>

---

## 8. Data Quality Problems Identified

Quantified during pre-cleaning profiling (`notebooks/03_data_quality_assessment.ipynb` & `reports/before/`):

| Defect Category | Scope in Raw Data (`16,071` rows) | Analytical Impact |
|---|---|---|
| **Character Encoding** | `cp1252` smart quotes (byte `0x92`) | Fails strict UTF-8 ingestion |
| **Literal `'NULL'` Tokens** | `8,581` cells across `7` columns | Corrupts missingness metrics and category counts |
| **Exact Duplicates** | `33` redundant rows (`59` rows involved) | Inflates ward and agency complaint counts |
| **Near-Duplicates** | `62` retained rows (`30` groups sharing timestamp, title & description) | Represent genuine ticket lifecycle updates (e.g., *Resolved* -> *Re-opened*) |
| **Mixed Date Formats** | `6,405` `M-D-YYYY` + `9,666` `M/D/YYYY` strings | `dayfirst=True` introduces `79` chronological inversions vs `0` for `dayfirst=False` |
| **Inconsistent Taxonomy** | `3,328` variant cells across agency, category & sub-category | Splits identical topics across synonyms, full names, casing, and typos |
| **Missing Lookup Labels** | `ward_title` (`32`), `category_id` (`32`), `category_title` (`32`), `sub_category_title` (`18`), `civic_agency_title` (`36` with ID) | Incomplete grouping keys despite valid foreign-key IDs |
| **Whitespace & NBSP Noise** | `34` leading/trailing/`\xa0` values; `2,848` internal-space/newline edits | Creates invisible duplicate labels and messy text |
| **Optional & Unmapped Nulls** | `7,193` `address` (`7,163` post-dedup), `619` `civic_agency_id` (`616` post-dedup) | Risk of massive data loss if rows are dropped blindly |

---

## 9. Cleaning Methodology

Every transformation in `src/cleaning.py` is deterministic, logged to `reports/cleaning_log.csv`, and backed by an explicit engineering justification:

| Stage | Operation | Action & Exact Counts | Justification |
|---|---|---|---|
| **1** | Missing Token Normalization | Replaced `8,581` literal `'NULL'` / empty strings with native `NaN` | Enables accurate missing-value profiling and numeric casting |
| **2** | Exact Deduplication | Kept first occurrence; moved `33` exact duplicate rows to `rejected_records.csv` | Eliminates double-counting with full auditability |
| **3** | Text Normalization | Fixed `34` edge/NBSP (`\xa0`) issues and collapsed repeated internal spaces/newlines across `2,848` cells (`title`: `758`, `description`: `1,959`, `address`: `103`, `sub_category_title`: `28`) | Prevents formatting noise from fragmenting text/category keys |
| **4** | Deterministic Lookup Recovery | Recovered `150` missing values via verified ID mappings (`ward_title`: `32`, `sub_category_title`: `18`, `category_id`: `32`, `category_title`: `32`, `civic_agency_title`: `36`) | Zero guessing; skips ambiguous legacy `sub_category_id` keys (`12` IDs) |
| **5** | Taxonomy Standardization | Mapped `3,324` post-dedup variants (`116` agency, `870` category, `2,338` sub-category) via `config.yaml`; assigned `'Unknown'` to `616` missing `civic_agency_title` rows | Unifies reporting labels while preserving unassigned complaints (`4` of the `3,328` raw variants were inside the `33` rejected duplicates) |
| **6** | Date Standardization | Parsed mixed `M-D-YYYY` and `M/D/YYYY` strings with `dayfirst=False` to `datetime64` | Confirmed `0` chronological inversions with month-first vs `79` with day-first |
| **7** | Bounds & Non-Destructive Flags | Cast IDs/counts to `Int64`, coordinates to `float64`; flagged `62` near-duplicates, `147` >p99 comment outliers (`max=115`), `7,163` missing addresses, `8` suspect strings | Preserves real civic hotspots and lifecycle updates for analyst filtering |

> **Profiling Metric Nuance (`58` vs. `62` Near-Duplicates):** `src/profiling.py` masks exact duplicates with `~trimmed.duplicated(keep=False)` before counting near-duplicates; `4` rows overlapped exact-duplicate and near-duplicate groups pre-dedup (`58`), and once the `33` extra copies were removed, all `62` retained rows across `30` groups are counted and flagged.

---

## 10. Before-and-After Results

![Before vs After Data Quality Summary](docs/images/before_after_summary.png)

| Metric | Before | After | Outcome |
|---|---:|---:|---|
| **Total rows** | `16,071` | `16,038` | `99.79%` retained (`33` exact duplicates rejected) |
| **Exact duplicates** | `33` | `0` | `100%` eliminated & archived |
| **Mixed date formats** | `6,405` | `0` | Unified to ISO-8601 `datetime64` (`0` inversions) |
| **Inconsistent taxonomy variants** | `3,328` | `0` | `3,324` standardized post-dedup (`4` in rejected dups) |
| **Missing values (orig. 17 cols)** | `8,581` | `7,779` | `802` resolved (`150` recovered, `616` `'Unknown'`, `36` in rejected dups); `7,779` preserved |

### Verification Highlights
- **99.79% records retained** (`16,038` cleaned + `33` rejected = `16,071` raw).
- **4,090 standardized or recovered values** (`150` ID-lookup recoveries + `3,324` mapped taxonomy variants + `616` `'Unknown'` agency assignments).
- **Missing values clearly separated:** Only `7,163` optional street `address` cells (`44.66%`) and `616` unmapped `civic_agency_id` cells (`3.84%`) remain missing after cleaning—all intentionally preserved as `NaN`/`<NA>` with zero synthetic fabrication.
- **10 / 10 pipeline validation checks passed** (`reports/after/validation_summary.csv`).
- **7 / 7 automated `pytest` tests passed** (`tests/`).

---

## 11. Data Validation and Reproducibility

### Two-Layer Quality Assurance
1. **Automated Software Tests (`python -m pytest -v` — 7 / 7 PASSED):** Unit and integration tests in `tests/` (`test_cleaning.py` [4], `test_validation.py` [2], `test_pipeline.py` [1]) verifying cleaning logic, injected-defect detection, and rerun idempotency on synthetic fixtures.
2. **Runtime Pipeline Validation (`src/validation.py` — 10 / 10 PASSED):** Executed automatically at step `[9/14]` of `python main.py` against the real `16,071`-row dataset:
   - `row_reconciliation` (`16071 == 16038 + 33`)
   - `no_unexpected_data_loss` (`99.79%` retained, `0.00%` non-duplicate rejections)
   - `no_exact_duplicates` (`0`)
   - `output_schema_consistent` (all `17` base columns present)
   - `critical_fields_non_null` (`0` nulls across `11` critical fields)
   - `valid_datetime_range` (`2019-01-01 06:33:00` to `2022-07-31 20:08:00`)
   - `numeric_and_geo_bounds` (`lat=[12.7123, 13.1828]`, `lon=[77.4309, 77.8094]`, `comment_count >= 0`)
   - `approved_status_values` (subset of approved status list)
   - `categories_standardized` (`0` unmapped variants)
   - `no_whitespace_or_nbsp` (`0` trailing/leading/NBSP violations)

### Reproducibility & Raw Data Integrity
- Running `python main.py` twice consecutively produces **0 SHA-256 hash mismatches** across all deterministic CSV and Parquet outputs (`intermediate_processed_data.parquet`, `cleaned_complaints.{csv,parquet}`, `rejected_records.csv`, `reports/before/*.csv`, `reports/after/*.csv`, `rows_dropped_summary.csv`, `before_after_comparison.csv`).
- `reports/cleaning_log.csv` is identical across runs excluding the UTC execution `timestamp` column.
- `data/raw/civic_complaints.csv` remains read-only and unmodified (`SHA-256`: `482489b205b6085b4d1e972c44ca9dccee0960b0b29a79fc04961da26fe0f2ba`).

---

## 12. Visualizations and Insights

Key charts generated directly from the pipeline (`reports/visualizations/`):

| Data Quality Dimension Summary | Row Reconciliation |
| :---: | :---: |
| ![Overall Data Quality Improvement](reports/visualizations/07_data_quality_improvement_summary.png) | ![Row Reconciliation](reports/visualizations/03_row_reconciliation.png) |

| Missing Values Before vs. After | Standardized Categories & Civic Agencies |
| :---: | :---: |
| ![Missing Values Before vs After](reports/visualizations/01_missing_values_before_after.png) | ![Category and Agency Distribution](reports/visualizations/04_category_and_agency_distribution.png) |

| Monthly Complaint Trends & Status Breakdown |
| :---: |
| ![Monthly Complaint Trends and Status](reports/visualizations/06_complaint_trends_and_status.png) |

**Interactive & HTML Reports:**
- Full responsive HTML report: [reports/data_quality_report.html](reports/data_quality_report.html)
- Interactive Plotly charts: [Category Distribution](reports/visualizations/04_category_distribution_interactive.html) | [Complaint Trends](reports/visualizations/06_complaint_trends_interactive.html)
- Detailed portfolio audit: [reports/final_project_audit.md](reports/final_project_audit.md)

**Analytical Insights:**
- **BBMP handles 80.5% of cleaned complaints** (`12,914` of `16,038` after unifying *Bruhat Bengaluru Mahanagara Palike* with `BBMP`), followed by `BTP` (`970`) and `BWSSB` (`659`).
- **Roads & Waste dominate civic demand:** *Mobility - Roads, Footpaths and Infrastructure* (`5,059`) and *Garbage and Unsanitary Practices* (`3,933`) account for `56.1%` of all complaints, followed by *Streetlights* (`1,498` once *Street lighting* is consolidated).
- **Resolution Backlog:** `54.8%` (`8,795`) of complaints remain `Open`, `30.7%` (`4,928`) are `Resolved`, and `10.3%` (`1,651`) are `On-the-Job`.

---

## 13. Installation and Setup Instructions

```bash
# 1. Clone the repository
git clone https://github.com/Abhishek-kokkari/Bengaluru-Civic-Data-analytics.git
cd Bengaluru-Civic-Data-analytics

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

# 3. Install pinned minimum dependencies
pip install -r requirements.txt
```

Place the raw dataset at `data/raw/civic_complaints.csv` before executing the pipeline.

---

## 14. How to Execute the Pipeline

```bash
# Run the complete 14-step cleaning, validation, and reporting pipeline
python main.py

# Optional: run with a custom configuration file
python main.py --config path/to/config.yaml

# Run the automated pytest test suite (7 tests)
python -m pytest -v

# Execute all 5 notebooks sequentially
python -m nbconvert --to notebook --execute --inplace notebooks/*.ipynb
```

---

## 15. Project Directory Structure

```text
Bengaluru-Civic-Data-analytics/
├── docs/
│   ├── project_architecture.png
│   ├── data_cleaning_workflow.png
│   └── images/
│       └── before_after_summary.png
├── data/
│   ├── raw/.gitkeep                     # Local raw CSV (gitignored)
│   ├── interim/.gitkeep                 # Intermediate Parquet snapshot (gitignored)
│   ├── cleaned/.gitkeep                 # Cleaned CSV & Parquet outputs (gitignored)
│   └── rejected/.gitkeep                # Rejected exact duplicates CSV (gitignored)
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_exploratory_data_analysis.ipynb
│   ├── 03_data_quality_assessment.ipynb
│   ├── 04_cleaning_validation.ipynb
│   └── 05_before_after_analysis.ipynb
├── reports/
│   ├── before/                          # 5 pre-cleaning profiling CSVs
│   ├── after/                           # 5 post-cleaning profiling & validation CSVs
│   ├── visualizations/                  # 7 PNG charts + 2 interactive Plotly HTMLs
│   ├── cleaning_log.csv
│   ├── rows_dropped_summary.csv
│   ├── before_after_comparison.csv
│   ├── data_quality_report.html
│   └── final_project_audit.md
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── data_loader.py
│   ├── profiling.py
│   ├── cleaning_logger.py
│   ├── cleaning.py
│   ├── validation.py
│   ├── reporting.py
│   └── visualization.py
├── tests/
│   ├── test_cleaning.py
│   ├── test_validation.py
│   └── test_pipeline.py
├── config.yaml
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 16. Key Learnings

- **Verify date conventions empirically:** Testing `dayfirst=False` vs `dayfirst=True` against chronological ordering (`0` vs `79` inversions) prevented subtle date corruption across `6,405` hyphenated records.
- **Avoid blind `dropna()`:** Preserving `7,163` missing optional `address` rows and `616` unmapped `civic_agency_id` rows retained `99.79%` of valid civic reports instead of discarding nearly half the dataset.
- **Separate exact duplicates from lifecycle updates:** Flagging `62` near-duplicate rows preserved legitimate status transitions (*Resolved* -> *Re-opened*) while eliminating `33` true duplicate rows.
- **Deterministic lookup recovery beats imputation heuristics:** Restricting title/ID recovery to verified 1-to-1 ID mappings restored `150` missing fields with zero fabrication risk.

---

## 17. Future Enhancements

- **GitHub Actions CI:** Automate `python -m pytest -v` on every pull request and commit.
- **Ward-Level Spatial Mapping:** Join `ward_id` against official BBMP ward GeoJSON boundaries for choropleth hotspot maps.
- **Fuzzy / NLP Duplicate Clustering:** Detect repeat citizen submissions across different timestamps using text similarity on `title` + `description`.
- **SLA & Turnaround Analytics:** Integrate complaint closure timestamps (`resolved_at`) if exposed in future portal extracts.
