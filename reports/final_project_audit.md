# Final Portfolio Readiness Audit — Bengaluru Civic Complaints Data Cleaning Pipeline

**Audit Date:** 2026-12-29  
**Audited Directory:** `D:\Data_Analytics_projects\Bengaluru Civic Data analytics`  
**Target GitHub Repository:** `https://github.com/Abhishek-kokkari/Bengaluru-Civic-Data-analytics`  

---

## 1. Project Completion Status

**Status: PORTFOLIO-READY (Verified End-to-End)**

All core pipeline modules (`src/`), orchestration (`main.py`), configuration (`config.yaml`), automated tests (`tests/`), five analytical notebooks (`notebooks/`), profiling/audit reports (`reports/`), and repository hygiene files (`.gitignore`, `requirements.txt`, `README.md`) are present, executable, and verified without modifying the working cleaning logic.

- **Automated Software Tests (`python -m pytest -v`):** **7 / 7 PASSED** (synthetic unit and end-to-end integration tests in `tests/`).
- **Pipeline Data Validation Checks (`src/validation.py`):** **10 / 10 PASSED** (runtime assertions executed by `python main.py` against the actual `16,071`-row dataset).
- **Jupyter Notebooks (`01`–`05`):** **5 / 5 EXECUTED CLEANLY** (`exit code 0`, zero cell errors).
- **Deterministic Reproducibility:** **VERIFIED** (`0` SHA-256 hash mismatches across all deterministic CSV/Parquet outputs between consecutive executions).

---

## 2. Technical Verification

### 2.1 Complete Project Folder Structure

Verified directory layout (excluding transient `.git/`, `.pytest_cache/`, and `__pycache__/`):

```text
Bengaluru Civic Data analytics/
├── .gitignore
├── config.yaml
├── main.py
├── README.md
├── requirements.txt
├── data/
│   ├── raw/
│   │   ├── .gitkeep
│   │   └── civic_complaints.csv                (8,361,680 bytes; ignored by Git)
│   ├── interim/
│   │   ├── .gitkeep
│   │   └── intermediate_processed_data.parquet (3,669,110 bytes; ignored by Git)
│   ├── cleaned/
│   │   ├── .gitkeep
│   │   ├── cleaned_complaints.csv              (8,772,951 bytes; ignored by Git)
│   │   └── cleaned_complaints.parquet          (3,701,705 bytes; ignored by Git)
│   └── rejected/
│       ├── .gitkeep
│       └── rejected_records.csv                (15,376 bytes; ignored by Git)
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_exploratory_data_analysis.ipynb
│   ├── 03_data_quality_assessment.ipynb
│   ├── 04_cleaning_validation.ipynb
│   └── 05_before_after_analysis.ipynb
├── reports/
│   ├── before/
│   │   ├── category_analysis.csv
│   │   ├── data_overview.csv
│   │   ├── data_quality_summary.csv
│   │   ├── duplicate_analysis.csv
│   │   └── missing_values.csv
│   ├── after/
│   │   ├── data_overview.csv
│   │   ├── data_quality_summary.csv
│   │   ├── duplicate_analysis.csv
│   │   ├── missing_values.csv
│   │   └── validation_summary.csv
│   ├── visualizations/
│   │   ├── 01_missing_values_before_after.png
│   │   ├── 02_duplicates_before_after.png
│   │   ├── 03_row_reconciliation.png
│   │   ├── 04_category_and_agency_distribution.png
│   │   ├── 04_category_distribution_interactive.html
│   │   ├── 05_quality_issues_before_after.png
│   │   ├── 06_complaint_trends_and_status.png
│   │   ├── 06_complaint_trends_interactive.html
│   │   └── 07_data_quality_improvement_summary.png
│   ├── before_after_comparison.csv
│   ├── cleaning_log.csv
│   ├── data_quality_report.html
│   ├── final_project_audit.md
│   └── rows_dropped_summary.csv
├── src/
│   ├── __init__.py
│   ├── cleaning.py
│   ├── cleaning_logger.py
│   ├── config.py
│   ├── data_loader.py
│   ├── profiling.py
│   ├── reporting.py
│   ├── validation.py
│   └── visualization.py
└── tests/
    ├── test_cleaning.py
    ├── test_pipeline.py
    └── test_validation.py
```

### 2.2 Raw Dataset Integrity (SHA-256)

- **File:** `data/raw/civic_complaints.csv`
- **Size:** `8,361,680` bytes (`7.9743 MB`)
- **Detected Encoding:** `cp1252`
- **SHA-256:** `482489b205b6085b4d1e972c44ca9dccee0960b0b29a79fc04961da26fe0f2ba`
- **Result:** Raw source dataset remained **100% unmodified** across all notebook executions and pipeline runs.

### 2.3 Cleaning Functions & Documented Justifications (`src/cleaning.py`)

Every cleaning stage in `run_cleaning_pipeline` logs structured entries via `CleaningLogger` (`src/cleaning_logger.py`) capturing `cleaning_operation`, `column_name`, `issue_identified`, `affected_rows`, `removed_rows`, `modified_values`, `action_taken`, and `justification`:

1. `normalize_missing_tokens`: Converts literal null/empty tokens (`'NULL'`, `''`, etc.) across 7 columns into native `NaN` so `'NULL'` cannot pollute category counts.
2. `remove_exact_duplicates`: Drops `33` verified exact duplicate rows (`keep="first"`) and archives them in `data/rejected/rejected_records.csv` with `rejection_reason = "Exact duplicate record"`.
3. `normalize_text_columns`: Replaces `\xa0` and `\r\n`, strips edges, normalizes newlines in categorical/title fields, and collapses repeated horizontal spaces (`2,848` modified values across `title` [758], `description` [1,959], `address` [103], and `sub_category_title` [28]).
4. `recover_missing_titles_from_ids`: Deterministically recovers missing titles/IDs from verified ID lookups (`_build_unique_mapping` for `ward_id`, `sub_category_id`, plus modal canonical lookup for `civic_agency_id`).
5. `standardize_categories_and_agencies`: Applies `config.yaml` mappings for `civic_agency_title`, `category_title`, `sub_category_title`, and `complaint_status_title`, and assigns `'Unknown'` to unrecoverable missing `civic_agency_title`.
6. `standardize_dates_and_reject_invalid`: Parses mixed timestamps using `dayfirst=False, format="mixed", errors="coerce"` and validates `[2015, 2026]`.
7. `convert_and_validate_types_and_bounds`: Casts IDs/counts to `Int64` and coordinates to `float64`, enforcing Bengaluru bounding box (`lat` `[12.50, 13.50]`, `lon` `[77.00, 78.20]`), `ward_id` `[1, 250]`, and `comment_count >= 0`.
8. `flag_quality_indicators`: Non-destructively adds `is_near_duplicate`, `is_comment_outlier`, `is_address_missing`, and `is_suspect_text`.

### 2.4 Configuration, Dependencies & Git Hygiene

- **`requirements.txt`:** Lists `pandas>=2.2.0`, `numpy>=1.26.0`, `pyarrow>=15.0.0`, `duckdb>=1.0.0`, `pyyaml>=6.0.0`, `matplotlib>=3.8.0`, `seaborn>=0.13.0`, `plotly>=5.20.0`, `jupyter>=1.0.0`, `nbformat>=5.10.4`, `ipykernel>=6.29.0`, `pytest>=8.0.0`. All verified installed in Python `3.14.3` (including `nbconvert 7.17.0` via `jupyter 1.1.1`).
- **`.gitignore`:** Excludes `__pycache__/`, `.pytest_cache/`, `.venv/`, `.ipynb_checkpoints/`, IDE/OS metadata, and all large raw/interim/cleaned/rejected data artifacts (`data/raw/*.csv`, `data/interim/*.parquet`, `data/cleaned/*.csv`, `data/cleaned/*.parquet`, `data/rejected/*.csv`) while preserving `.gitkeep` placeholders.
- **Hardcoded paths / broken imports:** Zero hardcoded local paths in `main.py`, `config.yaml`, `src/*.py`, or `tests/*.py`. All paths resolve dynamically relative to `PROJECT_ROOT`.

---

## 3. Automated Tests vs. Pipeline Validation Checks

These two verification layers serve distinct purposes and are both passing:

### 3.1 Automated Software Tests (`python -m pytest -v`) — **7 / 7 PASSED**

Unit and integration tests in `tests/` run on controlled synthetic DataFrames and temporary directories to validate code correctness and regression safety:

- `tests/test_cleaning.py::test_normalize_missing_tokens_and_exact_duplicates` — **PASSED**
- `tests/test_cleaning.py::test_text_normalization_lookup_recovery_and_standardization` — **PASSED**
- `tests/test_cleaning.py::test_mixed_date_parsing_and_invalid_date_rejection` — **PASSED**
- `tests/test_cleaning.py::test_invalid_bounds_and_row_reconciliation` — **PASSED**
- `tests/test_pipeline.py::test_pipeline_end_to_end_and_reproducible_rerun` — **PASSED**
- `tests/test_validation.py::test_validation_passes_on_properly_cleaned_data` — **PASSED**
- `tests/test_validation.py::test_validation_catches_injected_duplicate` — **PASSED**

### 3.2 Pipeline Data Validation Checks (`src/validation.py`) — **10 / 10 PASSED**

Runtime data-quality assertions executed by `validate_cleaned_dataset` during `python main.py` against the actual `16,071`-row Bengaluru dataset (saved to `reports/after/validation_summary.csv`):

| # | Check Name | Status | Observed Result |
|---:|---|---|---|
| 1 | `row_reconciliation` | PASS | `raw=16071, cleaned=16038, rejected=33` |
| 2 | `no_unexpected_data_loss` | PASS | `99.79% retained (0.00% non-dup rejected)` |
| 3 | `no_exact_duplicates` | PASS | `0` |
| 4 | `output_schema_consistent` | PASS | `All present` (all 17 base columns) |
| 5 | `critical_fields_non_null` | PASS | `0` nulls across all 11 critical date/ID/category/geo/status fields |
| 6 | `valid_datetime_range` | PASS | `datetime64[us]`, `2019-01-01 06:33:00` to `2022-07-31 20:08:00` |
| 7 | `numeric_and_geo_bounds` | PASS | `lat=[12.7123,13.1828], lon=[77.4309,77.8094], cc_min=0` |
| 8 | `approved_status_values` | PASS | `All valid` |
| 9 | `categories_standardized` | PASS | `0` unmapped variant labels |
| 10 | `no_whitespace_or_nbsp` | PASS | `0` leading/trailing/NBSP issues |

### 3.3 Notebook Execution & Output Parity (`python -m nbconvert --to notebook --execute`)

All 5 notebooks executed cleanly with exit code `0` and **0 cell errors**:

- `01_data_understanding.ipynb` — **PASSED** (re-executed in-place; Cell 3 path output updated to `...\Bengaluru Civic Data analytics\data\raw\civic_complaints.csv`).
- `02_exploratory_data_analysis.ipynb` — **PASSED** (`0` output diffs vs saved outputs).
- `03_data_quality_assessment.ipynb` — **PASSED** (`0` output diffs vs saved outputs).
- `04_cleaning_validation.ipynb` — **PASSED** (only UTC execution timestamp differs in `CleaningLogger`; all counts and `10/10` checks match).
- `05_before_after_analysis.ipynb` — **PASSED** (`0` output diffs vs saved outputs).

### 3.4 Two-Run Reproducibility & Generated Reports

- Executing `python main.py` twice consecutively passed all `10/10` validation checks on both runs and produced **0 SHA-256 hash mismatches** across all deterministic outputs (`data/interim/intermediate_processed_data.parquet`, `data/cleaned/cleaned_complaints.csv`, `data/cleaned/cleaned_complaints.parquet`, `data/rejected/rejected_records.csv`, `reports/before/*.csv`, `reports/after/*.csv`, `reports/rows_dropped_summary.csv`, `reports/before_after_comparison.csv`).
- `reports/cleaning_log.csv` (`27` rows) matched identically across runs excluding the UTC `timestamp` column.
- Verified all `13` CSVs, `2` Parquet files (`cleaned_complaints.parquet` and `cleaned_complaints.csv` both `16,038` × `21`), `3` HTML files (`reports/data_quality_report.html` + `2` Plotly interactive charts), and `7` static PNG visualizations.

---

## 4. Data Quality Findings

### 4.1 Row Reconciliation

$$\text{16,071 original rows} = \text{16,038 cleaned retained rows (99.79\%)} + \text{33 rejected rows (0.21\%)}$$

- **Rejected Records (`33`):** 100% exact duplicates (`Exact duplicate record`). `0` invalid dates, `0` invalid coordinates, `0` negative comment counts, and `0` missing critical identifiers (`ward_id`, `sub_category_id`).

### 4.2 Explaining the `58` vs. `62` Near-Duplicate Discrepancy

- In `reports/before/duplicate_analysis.csv`, `near_duplicate_non_exact_involved_rows` is `58`.
- In `reports/after/duplicate_analysis.csv` and `cleaned_complaints["is_near_duplicate"]`, the count is `62` (across `30` unique `(created_at, title, description)` groups).
- **Root Cause:** `src/profiling.py` (`compute_duplicate_analysis`) calculates near-duplicate involved rows as:
  `(trimmed.duplicated(subset=valid_subset, keep=False) & ~trimmed.duplicated(keep=False)).sum()`.
  On the raw `16,071`-row dataset, `59` rows participate in exact-duplicate groups (`trimmed.duplicated(keep=False)`), and `4` of those exact-duplicate rows also share `(created_at, title, description)` with other non-exact-duplicate records. Masking out `~trimmed.duplicated(keep=False)` excludes those `4` overlapping rows pre-cleaning (`62 - 4 = 58`). After `remove_exact_duplicates(keep="first")` drops the `33` redundant copies, the retained records in those groups are no longer exact duplicates, so all `62` near-duplicate rows are counted and flagged.

### 4.3 Explaining `3,328` Raw Variants vs. `3,324` Standardized Variants & Total `4,090`

- **Why `3,328` became `3,324`:** In the raw `16,071`-row dataset, `3,328` cells match unstandardized variant keys configured in `config.yaml` (`civic_agency_title`, `category_title`, `sub_category_title`). Exactly **`4` of those variant cells resided inside the `33` exact duplicate rows** removed in step 2 (`remove_exact_duplicates`) prior to category standardization. Therefore, `3,328 - 4 = 3,324` post-deduplication variant cells were standardized (`116 + 870 + 2,338`).
- **Complete Breakdown of `4,090` Standardized or Recovered Values:**

| Operation | Column | Count | Verification |
|---|---|---:|---|
| Recover missing lookup value | `ward_title` | 32 | Deterministic 1-to-1 `ward_id` lookup (198 keys, 0 ambiguous) |
| Recover missing lookup value | `sub_category_title` | 18 | Deterministic unambiguous `sub_category_id` lookup |
| Recover missing lookup value | `category_id` | 32 | Deterministic unambiguous `sub_category_id` lookup |
| Recover missing lookup value | `category_title` | 32 | Deterministic unambiguous `sub_category_id` lookup |
| Recover missing lookup value | `civic_agency_title` | 36 | Modal lookup by `civic_agency_id` (dominant canonical acronym) |
| Standardize civic agency names | `civic_agency_title` | 116 | Config dictionary mapping (`Bruhat Bengaluru Mahanagara Palike` → `BBMP`, etc.) |
| Standardize category names | `category_title` | 870 | Config dictionary mapping (`Street lighting` → `Streetlights`, etc.) |
| Standardize sub-category names | `sub_category_title` | 2,338 | Config dictionary mapping (`Wrong parking` → `Wrong Parking`, etc.) |
| Standardize status values | `complaint_status_title` | 0 | All 6 status titles already canonical |
| Fill unrecoverable missing category | `civic_agency_title` | 616 | Explicit `'Unknown'` where `civic_agency_id` was missing |
| **Total Standardized / Recovered** | | **4,090** | **Exact match with `reports/before_after_comparison.csv`** |

### 4.4 Whitespace/NBSP (`34`) vs. Internal-Space Normalizations (`2,848`)

- `src/profiling.py` (`whitespace_or_nbsp_values = 34`) detects values containing leading/trailing whitespace or non-breaking spaces (`\xa0`).
- `normalize_text_columns` in `src/cleaning.py` fixes all `34` issues *and* collapses repeated internal horizontal whitespace and line breaks (`\r\n`/`\n`), updating `2,848` values (`title`: `758`, `description`: `1,959`, `address`: `103`, `sub_category_title`: `28`), bringing `whitespace_or_nbsp_values` down to `0`.

### 4.5 Missing-Value Integrity (Zero Fabrication)

- **Raw missing cells:** `8,581` across 7 columns (`address`: `7,193`, `civic_agency_title`: `655`, `civic_agency_id`: `619`, `ward_title`: `32`, `category_id`: `32`, `category_title`: `32`, `sub_category_title`: `18`).
- **Missing cells inside 33 rejected duplicates:** `30` `address`, `3` `civic_agency_id`, `3` `civic_agency_title`.
- **Cleaned missing cells (original 17 columns):** `7,779` (`address`: `7,163` [44.66%] and `civic_agency_id`: `616` [3.84%]). Neither IDs nor optional street addresses were fabricated. All 4 flag columns have `0` nulls.

### 4.6 Date Parsing Verification

- Raw `created_at` mixes `6,405` hyphenated (`M-D-YYYY`) and `9,666` slash-delimited (`M/D/YYYY`) timestamps (`16,071` total).
- Parsing with `dayfirst=False` (`format="mixed"`) yields `0` `NaT` values and **0 chronological inversions** (`2019-01-01 06:33:00` to `2022-07-31 20:08:00`), whereas `dayfirst=True` introduces **79 chronological inversions**.

---

## 5. Known Limitations

1. **Pre- vs. Post-Dedup Near-Duplicate Counting (`58` vs. `62`):** As explained in Section 4.2, `src/profiling.py` uses `~trimmed.duplicated(keep=False)`, which excludes exact-duplicate rows overlapping near-duplicate groups prior to deduplication.
2. **Unused Fallback Path in `config.yaml`:** `fallback_raw_data: "../raw/bengaluru_civic_complaints_raw.csv"` does not exist on disk; the primary `data/raw/civic_complaints.csv` is present and resolved first.
3. **Dataset Schema Constraints:** No unique `complaint_id` primary key or `resolved_at` timestamp exists in the raw source extract.
4. **Ambiguous Legacy Sub-Category IDs:** `12` `sub_category_id` values map to multiple titles in the source portal, so ID-based lookup recovery intentionally skips ambiguous keys to avoid guessing.

---

## 6. Remaining Improvements (Future Recommendations)

1. Optionally simplify `src/profiling.py` near-duplicate exclusion (`~trimmed.duplicated(keep="first")` instead of `keep=False`) in a future code release if pre- and post-dedup near-duplicate counts should align directly to `62`.
2. Add a GitHub Actions workflow (`.github/workflows/ci.yml`) to run `python -m pytest -v` on every commit.
3. Add fuzzy deduplication / NLP clustering on `title` + `description` and BBMP ward boundary GeoJSON support for downstream spatial analytics.
