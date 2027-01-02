# Bengaluru Civic Complaints – Automated Data Quality & Cleaning Pipeline

## 1. Project Overview

A reproducible Python data engineering and quality assurance pipeline that transforms raw Bengaluru civic grievance records into an analysis-ready dataset with full audit logging, automated data validation, interactive visualizations, and an HTML data quality dashboard.

---

## 2. Problem Statement

Real-world civic complaint extracts often contain quality defects that distort downstream analytics: Windows-1252 (`cp1252`) smart-quote encodings breaking strict UTF-8 readers, literal `'NULL'` string tokens, mixed date delimiter conventions (`M-D-YYYY` vs `M/D/YYYY`), exact duplicate submissions causing double-counting, synonymous agency and category labels (e.g., *Bruhat Bengaluru Mahanagara Palike* vs *BBMP*, *Street lighting* vs *Streetlights*), non-breaking spaces/repeated internal spacing, and missing lookup titles recoverable from foreign-key IDs.

---

## 3. Objectives

- Ingest the raw CSV safely as read-only without modifying or deleting the original source file.
- Detect character encoding automatically and support large files via chunked CSV streaming and Apache Parquet intermediate storage.
- Systematically profile and document data quality issues before and after cleaning.
- Apply deterministic, justified, non-destructive cleaning transformations (preserving valid edge cases and flagging anomalies rather than silently deleting rows).
- Reconcile every record deterministically: `Original rows = Retained rows + Rejected rows`.
- Generate before/after profiling CSVs, a row-level audit log, static/interactive charts, and a responsive HTML dashboard with a single command (`python main.py`).
- Verify software behavior with automated `pytest` tests (`7/7`) and output integrity with runtime pipeline validation checks (`10/10`).

---

## 4. Dataset Setup & Privacy Configuration

To avoid publishing large or potentially sensitive civic records to GitHub, `.gitignore` intentionally excludes all raw, interim, cleaned, and rejected data files (`data/raw/*.csv`, `data/interim/*.parquet`, `data/cleaned/*.csv`, `data/cleaned/*.parquet`, `data/rejected/*.csv`), while preserving directory structure via `.gitkeep` placeholders.

### How to Configure the Raw Dataset Locally

1. Obtain the Bengaluru civic complaints CSV extract (a `16,071`-row × `17`-column extract encoded in `cp1252` or UTF-8 matching `schema.expected_columns` in `config.yaml`).
2. Place the file at:
   ```text
   data/raw/civic_complaints.csv
   ```
   *(Alternatively, point `paths.raw_data` in `config.yaml` to your local file path.)*
3. Optional integrity check for the audited `7.97 MB` (`8,361,680` bytes) extract:
   ```powershell
   Get-FileHash data\raw\civic_complaints.csv -Algorithm SHA256
   # Expected: 482489B205B6085B4D1E972C44CA9DCCEE0960B0B29A79FC04961DA26FE0F2BA
   ```

---

## 5. Dataset Description

- **Coverage:** Bengaluru civic complaints spanning **2019-01-01 06:33:00** to **2022-07-31 20:08:00** across `198` wards and `10` named civic agencies plus `Unknown` (`BBMP`, `BTP`, `BWSSB`, `Unknown`, `KSPCB`, `BESCOM`, `BCP`, `BMTC`, `KSFES`, `KSRTC`, `BDA`).
- **Raw Dimensions:** `16,071` rows × `17` columns (`8,361,680` bytes / `7.9743 MB` on disk, `cp1252` encoded).
- **Source Columns (17):**
  - **Timestamp:** `created_at`
  - **Identifiers:** `ward_id`, `category_id`, `sub_category_id`, `civic_agency_id` *(no unique `complaint_id` primary key exists in the raw source)*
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
| PyArrow | Apache Parquet serialization (`interim` and `cleaned`) |
| DuckDB | Analytical frequency aggregation in profiling |
| PyYAML | Externalized rules and schema configuration (`config.yaml`) |
| Matplotlib & Seaborn | Static diagnostic charts (PNG) |
| Plotly | Interactive HTML category and time-series charts |
| Jupyter & nbconvert | Step-by-step exploratory, quality, and validation notebooks |
| pytest | Automated unit and end-to-end integration testing |

---

## 7. Project Architecture

```text
Bengaluru Civic Data analytics/          # (or Bengaluru-Civic-Data-analytics/ on GitHub clone)
├── data/
│   ├── raw/.gitkeep                     # Place local civic_complaints.csv here (gitignored)
│   ├── interim/.gitkeep                 # Generated intermediate_processed_data.parquet (gitignored)
│   ├── cleaned/.gitkeep                 # Generated cleaned_complaints.{csv,parquet} (gitignored)
│   └── rejected/.gitkeep                # Generated rejected_records.csv (gitignored)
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
│   ├── before/                          # Pre-cleaning profiling CSVs (5 files)
│   ├── after/                           # Post-cleaning profiling & validation CSVs (5 files)
│   ├── visualizations/                  # 7 static PNG charts + 2 interactive Plotly HTML charts
│   ├── cleaning_log.csv
│   ├── rows_dropped_summary.csv
│   ├── before_after_comparison.csv
│   ├── data_quality_report.html
│   └── final_project_audit.md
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

1. `notebooks/01_data_understanding.ipynb` — Inspects file metadata, encoding (`cp1252`), head/tail rows, memory footprint (`9.74 MB` in memory), column types, and unique counts.
2. `notebooks/02_exploratory_data_analysis.ipynb` — Explores numerical distributions (`comment_count` max `115`), complaint categories, agency share, status donut chart, top wards, and monthly/yearly trends.
3. `notebooks/03_data_quality_assessment.ipynb` — Quantifies missing `'NULL'` tokens (`8,581`), exact and near-duplicates, mixed `M-D-YYYY` / `M/D/YYYY` date inversion testing, category variants (`3,328`), and whitespace/NBSP issues (`34`).
4. `notebooks/04_cleaning_validation.ipynb` — Executes `src/cleaning.py` and `src/validation.py` step-by-step, displays the quality flag counts and audit log, and verifies all `10/10` validation checks.
5. `notebooks/05_before_after_analysis.ipynb` — Compares before/after profiling outputs, row reconciliation (`16,071 = 16,038 + 33`), and visual improvements.

---

## 9. Cleaning Methodology & Decision Justifications

`main.py` orchestrates a deterministic 14-step workflow invoking `src/cleaning.py` with every transformation recorded in `reports/cleaning_log.csv`:

| Operation | Problem Detected | Action Taken | Justification |
|---|---|---|---|
| Encoding Detection | Raw CSV failed strict UTF-8 at byte `0x92` | Auto-detected `cp1252`, normalized outputs to UTF-8 | Prevents `UnicodeDecodeError` and preserves punctuation |
| Missing Token Normalization | `8,581` literal `'NULL'` cells across 7 columns | Converted `'NULL'` / empty tokens to native `NaN` | Prevents `'NULL'` from polluting category/text aggregations |
| Exact Deduplication | `33` exact duplicate rows (`59` rows involved) | Kept first occurrence; archived copies to `rejected_records.csv` | Prevents double-counting while maintaining full auditability |
| Text Normalization | `34` leading/trailing/NBSP (`\xa0`) issues; `2,848` field values with repeated internal spaces/newlines | Trimmed edges, replaced `\xa0`, normalized newlines, collapsed internal spaces | Ensures clean grouping keys (`title`: `758`, `description`: `1,959`, `address`: `103`, `sub_category_title`: `28`) |
| Lookup Recovery (`150`) | Missing `ward_title` (`32`), `sub_category_title` (`18`), `category_id` (`32`), `category_title` (`32`), `civic_agency_title` (`36` with ID) | Deterministically recovered via verified ID lookups | Zero fabrication; restores missing labels only from verified IDs |
| Category & Agency Standardization (`3,324`) | `3,328` raw variant cells (`4` removed in exact duplicates; `3,324` post-dedup: `116` agency, `870` category, `2,338` sub-category) | Applied documented `config.yaml` mapping dictionaries | Consolidates fragmented labels (e.g., *Street lighting* -> *Streetlights*) |
| Unrecoverable Missing Agencies (`616`) | `616` retained rows missing both `civic_agency_id` and title | Assigned explicit `'Unknown'` title; kept `civic_agency_id` as `<NA>` | Preserves valid complaints without inventing agency IDs |
| Optional Address Missingness | `7,163` retained rows missing optional `address` | Preserved `NaN` and added `is_address_missing` flag | Coordinates and `location` are complete; dropping `44.66%` would cause severe data loss |
| Date Standardization | `6,405` hyphenated (`M-D-YYYY`) vs `9,666` slash (`M/D/YYYY`) timestamps | Parsed month-first (`dayfirst=False`) to `datetime64` | Verified `0` chronological inversions with month-first vs `79` with day-first |
| Non-Destructive Flagging | `62` near-duplicate rows (`30` groups), `147` >p99 comment outliers (`max=115`), `8` suspect strings | Added `is_near_duplicate`, `is_comment_outlier`, `is_suspect_text` | Retains legitimate lifecycle updates (e.g., *Re-opened*) and civic hotspots |

### Profiling vs. Cleaning Metric Notes

- **34 Whitespace/NBSP Issues vs. 2,848 Text Normalizations:** `src/profiling.py` (`whitespace_or_nbsp_values = 34`) specifically counts values with **leading/trailing whitespace** or **non-breaking spaces (`\xa0`)**. `normalize_text_columns` in `src/cleaning.py` fixes all `34` of those issues *and* collapses **repeated internal horizontal spaces** and line-ending variations (`\r\n`/`\n`), updating `2,848` cells total (`title`: `758`, `description`: `1,959`, `address`: `103`, `sub_category_title`: `28`).
- **3,328 Raw Variants vs. 3,324 Standardized Variants:** `3,328` unstandardized category/agency/sub-category values exist in the raw `16,071`-row dataset; `4` of those occur inside the `33` exact duplicate rows removed before standardization, leaving `3,324` post-deduplication variants mapped (`116 + 870 + 2,338`).
- **58 Pre-Cleaning vs. 62 Post-Cleaning Near-Duplicates:** `src/profiling.py` excludes rows involved in exact-duplicate groups (`~trimmed.duplicated(keep=False)`) when counting near-duplicates; `4` rows overlapped both sets pre-deduplication (`58`), and once the `33` extra copies were removed, all `62` rows across `30` unique `(created_at, title, description)` groups are counted and flagged.

---

## 10. Validation, Testing & Reproducibility

### Automated Tests vs. Pipeline Validation Checks

- **Automated Software Tests (`python -m pytest -v` — 7 / 7 PASSED):** Unit and integration tests in `tests/` (`test_cleaning.py` [4], `test_validation.py` [2], `test_pipeline.py` [1]) using controlled synthetic fixtures to verify transformations, schema/bounds assertions, and end-to-end rerun stability.
- **Pipeline Data Validation Checks (`src/validation.py` — 10 / 10 PASSED):** Runtime assertions executed automatically on every `python main.py` run against the real `16,071`-row dataset (`reports/after/validation_summary.csv`):
  1. `row_reconciliation` (`16071 == 16038 + 33`)
  2. `no_unexpected_data_loss` (`99.79%` retained, `0.00%` non-duplicate rejections)
  3. `no_exact_duplicates` (`0`)
  4. `output_schema_consistent` (all `17` base columns present)
  5. `critical_fields_non_null` (`0` nulls across critical date/ID/category/geo/status fields)
  6. `valid_datetime_range` (`datetime64[us]`, `2019-01-01 06:33:00` to `2022-07-31 20:08:00`)
  7. `numeric_and_geo_bounds` (`lat=[12.7123, 13.1828]`, `lon=[77.4309, 77.8094]`, `comment_count >= 0`)
  8. `approved_status_values` (subset of approved status taxonomy)
  9. `categories_standardized` (`0` unmapped variant labels remaining)
  10. `no_whitespace_or_nbsp` (`0` leading/trailing/NBSP issues remaining)

### Reproducibility Process

Running `python main.py` twice consecutively overwrites all outputs deterministically (no append-mode drift). Across two verified runs, all deterministic CSV and Parquet outputs (`data/interim/intermediate_processed_data.parquet`, `data/cleaned/cleaned_complaints.{csv,parquet}`, `data/rejected/rejected_records.csv`, `reports/before/*.csv`, `reports/after/*.csv`, `reports/rows_dropped_summary.csv`, `reports/before_after_comparison.csv`) produced identical SHA-256 hashes, `reports/cleaning_log.csv` remained identical excluding the UTC execution `timestamp` column, and `data/raw/civic_complaints.csv` remained unmodified.

---

## 11. Output Reports

- `reports/before/` & `reports/after/` — `data_overview.csv`, `missing_values.csv`, `duplicate_analysis.csv`, `data_quality_summary.csv`, `category_analysis.csv` (before), and `validation_summary.csv` (after).
- `reports/cleaning_log.csv` — Timestamped audit trail of every cleaning operation (`27` logged operations).
- `reports/rows_dropped_summary.csv` — Non-overlapping row reconciliation breakdown.
- `reports/before_after_comparison.csv` — Side-by-side before/after comparison table.
- `reports/data_quality_report.html` — White-themed responsive HTML dashboard.
- `reports/visualizations/` — 7 PNG diagnostic charts + 2 interactive Plotly HTML charts.
- `reports/final_project_audit.md` — Comprehensive portfolio readiness audit report.

---

## 12. Installation & Execution Instructions

### Setup

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Ensure the raw CSV is located at `data/raw/civic_complaints.csv` (see Section 4).

### Run the Full Pipeline (Single Command)

```bash
python main.py
# Optional custom config:
# python main.py --config path/to/config.yaml
```

### Run Automated Tests

```bash
python -m pytest -v
```

### Execute All Five Notebooks

```bash
python -m nbconvert --to notebook --execute --inplace notebooks/*.ipynb
```

---

## 13. Actual Before-and-After Results

| Metric | Before | After |
|---|---:|---:|
| Total rows | 16,071 | 16,038 |
| Total columns | 17 | 21 |
| Missing values (across original 17 columns) | 8,581 | 7,779 *(7,163 `address` + 616 `civic_agency_id`)* |
| Exact duplicate rows | 33 | 0 |
| Invalid / out-of-range records | 0 | 0 |
| Mixed date format rows | 6,405 | 0 |
| Inconsistent category/agency variants | 3,328 | 0 |
| Category/lookup values standardized or recovered | 0 | 4,090 *(150 recovered + 3,324 mapped + 616 `Unknown`)* |
| Retained records | 16,071 | 16,038 (99.79%) |
| Rejected records | 0 | 33 (0.21%) |
| Pipeline validation checks | — | **10 / 10 PASSED** |
| Automated `pytest` suite | — | **7 / 7 PASSED** |

---

## 14. Limitations

- The raw source dataset lacks a unique primary-key `complaint_id`, so near-duplicate detection relies on `(created_at, title, description)`.
- Historical resolution timestamps (`resolved_at`) are not present in the source schema, so turnaround-time SLA analysis cannot be computed from this extract alone.
- Some semantic sub-categories share legacy IDs in the source portal (12 `sub_category_id` values map to multiple titles), so missing label recovery is intentionally restricted to unambiguous 1-to-1 ID mappings.

---

## 15. Future Enhancements

- Add fuzzy deduplication or NLP clustering on `title` + `description` to link repeat citizen reports across days.
- Integrate BBMP ward boundary GeoJSON polygons for spatial choropleth mapping.
- Add a GitHub Actions workflow (`.github/workflows/ci.yml`) running `python -m pytest -v` on every push.
