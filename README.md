# Bengaluru Civic Complaints – Automated Data Quality & Cleaning Pipeline

## 1. Project Overview

A production-style, reproducible Python data engineering and quality assurance pipeline that transforms raw Bengaluru civic grievance records into an analysis-ready dataset with full audit logging, automated validation, interactive visualizations, and an HTML data quality dashboard.

---

## 2. Problem Statement

Real-world civic complaint extracts often suffer from silent quality defects that corrupt downstream analytics: mixed character encodings (`cp1252` smart quotes breaking UTF-8 readers), literal `'NULL'` string tokens, mixed date delimiter conventions (`M-D-YYYY` vs `M/D/YYYY`), duplicate submissions causing double-counting, synonymous agency/category labels (e.g., *Bruhat Bengaluru Mahanagara Palike* vs *BBMP*, *Street lighting* vs *Streetlights*), trailing newlines/whitespace, and missing lookup titles recoverable from foreign-key IDs.

---

## 3. Objectives

- Ingest the raw CSV safely without modifying or deleting the original source file.
- Detect character encoding automatically and support large files via chunked CSV streaming and Apache Parquet intermediate storage.
- Systematically diagnose and document all data quality issues before cleaning.
- Apply transparent, justified, non-destructive cleaning transformations (preserving valid edge cases and flagging anomalies rather than silently deleting rows).
- Reconcile every record deterministically: `Original rows = Retained rows + Rejected rows`.
- Generate before/after profiling CSVs, a row-level audit log, charts, and a responsive HTML report with one command (`python main.py`).
- Validate output integrity via automated pipeline checks and `pytest` unit/integration tests.

---

## 4. Dataset Source

- **Original local workspace dataset:** `../raw/bengaluru_civic_complaints_raw.csv` (copied read-only to `data/raw/civic_complaints.csv` with identical SHA-256 checksum).
- **Coverage:** Bengaluru civic complaints spanning **2019-01-01** to **2022-07-31** across 198 wards and multiple civic agencies (`BBMP`, `BTP`, `BWSSB`, `KSPCB`, `BESCOM`, `BCP`, `BMTC`, `KSFES`, `KSRTC`, `BDA`).

---

## 5. Dataset Description

- **Raw Dimensions:** `16,071` rows × `17` columns (`7.97 MB` on disk, `cp1252` encoded).
- **Columns:**
  - **Timestamp:** `created_at`
  - **Identifiers:** `ward_id`, `category_id`, `sub_category_id`, `civic_agency_id` *(note: no unique `complaint_id` column exists in the raw source)*
  - **Categorical:** `ward_title`, `category_title`, `sub_category_title`, `civic_agency_title`, `complaint_status_title`
  - **Numerical / Geographic:** `latitude`, `longitude`, `comment_count`
  - **Free Text:** `title`, `description`, `location`, `address`
- **Pipeline Quality Flag Columns Added (4):** `is_near_duplicate`, `is_comment_outlier`, `is_address_missing`, `is_suspect_text` (bringing cleaned output to `21` columns).

---

## 6. Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.14 (3.11+ compatible) | Core language |
| Pandas & NumPy | Tabular cleaning, typing, and missing-value handling |
| PyArrow | Efficient Parquet serialization (`interim` and `cleaned`) |
| DuckDB | Analytical frequency aggregation |
| PyYAML | Externalized cleaning rules and schema configuration (`config.yaml`) |
| Matplotlib & Seaborn | Static diagnostic charts (PNG) |
| Plotly | Interactive HTML category and time-series charts |
| Jupyter Notebook | Step-by-step exploratory and validation notebooks |
| pytest | Automated unit and end-to-end pipeline testing |

---

## 7. Project Architecture

```text
bengaluru-civic-data-cleaning-pipeline/
├── data/
│   ├── raw/civic_complaints.csv
│   ├── interim/intermediate_processed_data.parquet
│   ├── cleaned/
│   │   ├── cleaned_complaints.csv
│   │   └── cleaned_complaints.parquet
│   └── rejected/rejected_records.csv
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_exploratory_data_analysis.ipynb
│   ├── 03_data_quality_assessment.ipynb
│   ├── 04_cleaning_validation.ipynb
│   └── 05_before_after_analysis.ipynb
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
├── reports/
│   ├── before/
│   ├── after/
│   ├── visualizations/
│   ├── cleaning_log.csv
│   ├── rows_dropped_summary.csv
│   ├── before_after_comparison.csv
│   └── data_quality_report.html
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

## 8. Notebook Explanations

1. `01_data_understanding.ipynb` — Inspects file metadata, encoding (`cp1252`), head/tail rows, memory footprint, column types, and unique counts.
2. `02_exploratory_data_analysis.ipynb` — Explores numerical distributions, complaint categories, agency share, status donut chart, top wards, outlier complaints, and monthly/yearly trends.
3. `03_data_quality_assessment.ipynb` — Documents all 10 quality dimensions (literal `'NULL'` tokens, exact & near-duplicates, mixed `M-D-YYYY` / `M/D/YYYY` date verification, category variants, whitespace/NBSP, suspect text) and builds a quantified issue table.
4. `04_cleaning_validation.ipynb` — Imports and executes the exact `src/cleaning.py` and `src/validation.py` functions step-by-step and prints the audit log and validation checks.
5. `05_before_after_analysis.ipynb` — Compares before/after profiling outputs, row reconciliation, and visual improvements.

---

## 9. Cleaning Operations & Decision Justifications

| Operation | Problem Detected | Action Taken | Justification |
|---|---|---|---|
| Encoding Detection | Raw CSV failed strict UTF-8 at byte `0x92` | Auto-detected `cp1252`, normalized output to UTF-8 | Prevents `UnicodeDecodeError` and preserves punctuation |
| Missing Token Normalization | `8,581` literal `'NULL'` cells across 7 columns | Converted `'NULL'` / empty strings to native `NaN` | Prevents `'NULL'` from polluting category/text aggregations |
| Exact Deduplication | `33` exact duplicate rows (`59` rows involved) | Kept first occurrence; archived copies to `rejected_records.csv` | Prevents double-counting while maintaining full auditability |
| Text Normalization | `34` values with trailing `\n`, `\xa0`, or whitespace; extra spaces | Stripped whitespace, replaced `\xa0`, collapsed repeated spaces | Ensures clean grouping keys and readable descriptions |
| Lookup Recovery | Missing `ward_title` (`32`), `category_id` (`32`), `category_title` (`32`), `sub_category_title` (`18`), `civic_agency_title` (`36` with ID) | Deterministically recovered via verified 1-to-1 ID lookups | Zero fabrication; restores missing labels from exact parent IDs |
| Category & Agency Standardization | Full agency names (`116`), category synonyms (`870`), sub-category casing/typos (`2,338`) | Applied documented `config.yaml` mapping dictionaries | Consolidates fragmented labels (e.g., *Street lighting* -> *Streetlights*) |
| Unrecoverable Missing Agencies | `616` rows (post-dedup) missing both `civic_agency_id` and title | Assigned explicit `'Unknown'` title; kept `civic_agency_id` as `<NA>` | Preserves valid complaints without inventing agency IDs |
| Optional Address Missingness | `7,163` retained rows missing optional `address` | Preserved `NaN` and added `is_address_missing` flag | Coordinates and `location` are complete; dropping 44.8% would cause massive data loss |
| Date Standardization | `6,405` hyphenated (`M-D-YYYY`) vs `9,666` slash (`M/D/YYYY`) timestamps | Parsed month-first (`dayfirst=False`) to ISO `datetime64` | Verified 0 chronological inversions with month-first vs 79 with day-first |
| Non-Destructive Flagging | `62` near-duplicate rows, `147` >p99 comment outliers (`max=115`), `8` suspect test strings | Added boolean flags (`is_near_duplicate`, `is_comment_outlier`, `is_suspect_text`) | Retains legitimate lifecycle updates (e.g. *Re-opened*) and civic hotspots |

---

## 10. Output Reports

- `reports/before/` & `reports/after/` — `data_overview.csv`, `missing_values.csv`, `duplicate_analysis.csv`, `data_quality_summary.csv`, `category_analysis.csv` (before), and `validation_summary.csv` (after).
- `reports/cleaning_log.csv` — Timestamped audit trail of every operation.
- `reports/rows_dropped_summary.csv` — Non-overlapping row reconciliation breakdown.
- `reports/before_after_comparison.csv` — Side-by-side summary table.
- `reports/data_quality_report.html` — White-themed responsive HTML dashboard.
- `reports/visualizations/` — 7 PNG diagnostic charts + 2 interactive Plotly HTML charts.

---

## 11. Installation & Execution Instructions

### Setup

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Place the raw CSV at `data/raw/civic_complaints.csv` (if not already present).

### Run the Full Pipeline (One Command)

```bash
python main.py
```

### Run Automated Tests

```bash
pytest -v
```

---

## 12. Actual Before-and-After Results

| Metric | Before | After |
|---|---:|---:|
| Total rows | 16,071 | 16,038 |
| Total columns | 17 | 21 |
| Missing values (across original 17 columns) | 8,581 | 7,779 *(7,163 `address` + 616 `civic_agency_id`)* |
| Exact duplicate rows | 33 | 0 |
| Invalid / out-of-range records | 0 | 0 |
| Mixed date format rows | 6,405 | 0 |
| Inconsistent category/agency variants | 3,328 | 0 |
| Category/lookup values standardized or recovered | 0 | 4,090 |
| Retained records | 16,071 | 16,038 (99.79%) |
| Rejected records | 0 | 33 (0.21%) |
| Validation checks passed | — | **10 / 10 PASSED** |

---

## 13. Limitations

- The raw source dataset lacks a unique primary-key `complaint_id`, so near-duplicate detection relies on `(created_at, title, description)`.
- Historical resolution timestamps (`resolved_at`) are not present in the source schema, so turnaround-time SLA analysis cannot be computed from this extract alone.
- Some semantic sub-categories share legacy IDs in the source portal (e.g., `sub_category_id=715`), so missing label recovery is intentionally restricted to unambiguous 1-to-1 ID mappings.

---

## 14. Future Enhancements

- Add fuzzy deduplication or NLP clustering on `title` + `description` to link repeat citizen reports across days.
- Integrate BBMP ward boundary GeoJSON polygons for spatial choropleth mapping.
- Add CI workflow (GitHub Actions) running `pytest` on every commit.
