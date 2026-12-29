# Final Portfolio Readiness Audit — Bengaluru Civic Complaints Data Cleaning Pipeline

**Audit Date:** 2026-12-29  
**Audited Directory:** `D:\Data_Analytics_projects\Bengaluru Civic Data analytics`  
**Target GitHub Repository:** `https://github.com/Abhishek-kokkari/Bengaluru-Civic-Data-analytics`  

---

## 1. Project Completion Status

**Status: PORTFOLIO-READY (Verified End-to-End)**

All core pipeline modules (`src/`), orchestration (`main.py`), configuration (`config.yaml`), automated tests (`tests/`), five analytical notebooks (`notebooks/`), profiling/audit reports (`reports/`), and repository hygiene files (`.gitignore`, `requirements.txt`, `README.md`) are present, executable, and verified without modifying the working pipeline logic.

- **Automated Test Suite (`pytest -v`):** **7 / 7 PASSED** (`tests/test_cleaning.py`, `tests/test_validation.py`, `tests/test_pipeline.py`).
- **Pipeline Validation (`python main.py`):** **10 / 10 PASSED** across two consecutive executions.
- **Jupyter Notebooks (`01`–`05`):** **5 / 5 EXECUTED CLEANLY** (`exit code 0`, zero cell errors).
- **Deterministic Reproducibility:** **VERIFIED** (0 SHA-256 hash mismatches across all deterministic CSV/Parquet outputs between Run 1, Run 2, and pre-audit artifacts).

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
- **SHA-256 (Pre-audit):** `482489b205b6085b4d1e972c44ca9dccee0960b0b29a79fc04961da26fe0f2ba`
- **SHA-256 (Post-audit & two pipeline runs):** `482489b205b6085b4d1e972c44ca9dccee0960b0b29a79fc04961da26fe0f2ba`
- **Result:** Raw source dataset remained **100% unmodified**.

### 2.3 Cleaning Functions & Documented Justifications (`src/cleaning.py`)

Every cleaning stage in `run_cleaning_pipeline` records structured entries via `CleaningLogger` (`src/cleaning_logger.py`) with `cleaning_operation`, `column_name`, `issue_identified`, `affected_rows`, `removed_rows`, `modified_values`, `action_taken`, and `justification`:

1. `normalize_missing_tokens`: Converts literal null/empty tokens (`'NULL'`, `''`, etc.) across 7 columns into native `NaN` so `'NULL'` cannot pollute category counts.
2. `remove_exact_duplicates`: Drops `33` verified exact duplicate rows (`keep="first"`) and archives them in `data/rejected/rejected_records.csv` with `rejection_reason = "Exact duplicate record"`.
3. `normalize_text_columns`: Replaces `\xa0` and `\r\n`, strips edges, and collapses repeated horizontal spaces (`2,848` values across `title` [758], `description` [1,959], `address` [103], and `sub_category_title` [28]).
4. `recover_missing_titles_from_ids`: Deterministically recovers missing titles/IDs only from verified ID lookups (`_build_unique_mapping` for `ward_id`, `sub_category_id`, plus modal canonical lookup for `civic_agency_id`).
5. `standardize_categories_and_agencies`: Applies `config.yaml` mappings for `civic_agency_title`, `category_title`, `sub_category_title`, and `complaint_status_title`, and assigns `'Unknown'` to unrecoverable missing `civic_agency_title`.
6. `standardize_dates_and_reject_invalid`: Parses mixed timestamps using `dayfirst=False, format="mixed", errors="coerce"` and validates `[2015, 2026]`.
7. `convert_and_validate_types_and_bounds`: Casts IDs/counts to `Int64` and coordinates to `float64`, enforcing Bengaluru bounding box (`lat` `[12.50, 13.50]`, `lon` `[77.00, 78.20]`), `ward_id` `[1, 250]`, and `comment_count >= 0`.
8. `flag_quality_indicators`: Non-destructively adds `is_near_duplicate`, `is_comment_outlier`, `is_address_missing`, and `is_suspect_text`.

### 2.4 Configuration, Dependencies & Git Hygiene

- **`requirements.txt`:** Lists `pandas>=2.2.0`, `numpy>=1.26.0`, `pyarrow>=15.0.0`, `duckdb>=1.0.0`, `pyyaml>=6.0.0`, `matplotlib>=3.8.0`, `seaborn>=0.13.0`, `plotly>=5.20.0`, `jupyter>=1.0.0`, `nbformat>=5.10.4`, `ipykernel>=6.29.0`, `pytest>=8.0.0`. All installed and verified in Python `3.14.3` (including `nbconvert 7.17.0` via `jupyter 1.1.1`).
- **`.gitignore`:** Properly ignores `__pycache__/`, `.pytest_cache/`, `.venv/`, `.ipynb_checkpoints/`, IDE/OS metadata, and all large raw/interim/cleaned/rejected data files (`data/raw/*.csv`, `data/interim/*.parquet`, `data/cleaned/*.csv`, `data/cleaned/*.parquet`, `data/rejected/*.csv`) while preserving `.gitkeep` files.
- **Hardcoded paths / broken imports:** Zero hardcoded local paths in `main.py`, `config.yaml`, `src/*.py`, or `tests/*.py`. All paths resolve dynamically relative to `PROJECT_ROOT`.

---

## 3. Test Results

### 3.1 Automated Unit & Integration Tests (`python -m pytest -v`)

All **7 / 7** tests passed in `11.01s`:

- `tests/test_cleaning.py::test_normalize_missing_tokens_and_exact_duplicates` — **PASSED**
- `tests/test_cleaning.py::test_text_normalization_lookup_recovery_and_standardization` — **PASSED**
- `tests/test_cleaning.py::test_mixed_date_parsing_and_invalid_date_rejection` — **PASSED**
- `tests/test_cleaning.py::test_invalid_bounds_and_row_reconciliation` — **PASSED**
- `tests/test_pipeline.py::test_pipeline_end_to_end_and_reproducible_rerun` — **PASSED**
- `tests/test_validation.py::test_validation_passes_on_properly_cleaned_data` — **PASSED**
- `tests/test_validation.py::test_validation_catches_injected_duplicate` — **PASSED**

### 3.2 Notebook Execution & Output Parity (`python -m nbconvert --to notebook --execute`)

All 5 notebooks executed to scratch with exit code `0` and **0 cell errors**:

| Notebook | Execution | Saved vs Fresh Text Output Diffs | Pipeline Parity Notes |
|---|---:|---:|---|
| `01_data_understanding.ipynb` | PASSED | 1 | Cell 3 saved output displays older folder path (`...\bengaluru-civic-data-cleaning-pipeline\data\raw\civic_complaints.csv`); dimensions (`16,071 x 17`), encoding (`cp1252`), and counts match identically. |
| `02_exploratory_data_analysis.ipynb` | PASSED | 0 | Exact match (`max=115` comments, `2019-01-01` to `2022-07-31`). |
| `03_data_quality_assessment.ipynb` | PASSED | 0 | Exact match (`8,581` nulls, `33` exact dups, `0` MDY vs `79` DMY inversions). |
| `04_cleaning_validation.ipynb` | PASSED | 1 | Diff is solely the UTC execution timestamp in `CleaningLogger`; counts (`16,038` / `33`), flags (`62`, `147`, `7,163`, `8`), and `10/10` validation match. |
| `05_before_after_analysis.ipynb` | PASSED | 0 | Exact match with `reports/before_after_comparison.csv`, `rows_dropped_summary.csv`, and `validation_summary.csv`. |

### 3.3 Two-Run Reproducibility Verification (`python main.py` x 2)

Both consecutive runs completed with exit code `0` (`Validation: PASSED`) and produced **identical SHA-256 checksums** (zero mismatches) across all deterministic pipeline outputs:

- `data/interim/intermediate_processed_data.parquet`: `2f45542bdf3b24f7ebb2fafc715c4b7dda77326316d0e6b848ba0ff7828588f4`
- `data/cleaned/cleaned_complaints.csv`: `2fa62575c31f222ff352b9e012398b0292eff6accdda5b46a9e062193d0fd226`
- `data/cleaned/cleaned_complaints.parquet`: `3eaf592e4dce96f1e4c25e92ea3c08fe04052ecba1179d7da84c6ae3842cef6c`
- `data/rejected/rejected_records.csv`: `e56c39d9e130b61f2c071ec2ac035b0f98f9711916141bc105c05c143d1361c0`
- `reports/rows_dropped_summary.csv`: `01cc6aeacb70eb29a9ad20ecb894d2011d125e417a4dda74465cc45de968bcbb`
- `reports/before_after_comparison.csv`: `d1903410eae7dcf72e8cd45820630bad5cb4ff1357f1097159d68b26f77c1efb`
- All 5 CSVs in `reports/before/` and all 5 CSVs in `reports/after/` matched identically across runs.
- `reports/cleaning_log.csv` matched identically across runs when excluding the UTC `timestamp` column.

### 3.4 Generated Reports Verification

- **CSVs:** All 13 CSV files (`reports/before/*`, `reports/after/*`, `reports/cleaning_log.csv`, `reports/rows_dropped_summary.csv`, `reports/before_after_comparison.csv`) verified non-empty and consistent.
- **Parquet & CSV Parity:** `cleaned_complaints.parquet` and `cleaned_complaints.csv` both contain `16,038` rows × `21` columns in identical column order.
- **HTML Dashboard & Interactive Charts:** `reports/data_quality_report.html` (`24,413` bytes), `04_category_distribution_interactive.html` (`8,786` bytes), and `06_complaint_trends_interactive.html` (`8,899` bytes) verified valid HTML.
- **PNG Charts:** All 7 PNG charts (`01` through `07`) visually inspected and verified consistent with reported figures.

---

## 4. Data Quality Findings

### 4.1 Row Reconciliation

$$\text{16,071 original rows} = \text{16,038 cleaned retained rows (99.79\%)} + \text{33 rejected rows (0.21\%)}$$

- **Rejected Records (`33`):** 100% exact duplicates (`Exact duplicate record`). `0` invalid dates, `0` invalid coordinates, `0` negative comment counts, and `0` missing critical identifiers (`ward_id`, `sub_category_id`).

### 4.2 Duplicate & Near-Duplicate Verification

- **Exact Duplicates (`33` removed / `59` raw rows involved):** Verified across all 17 columns both before and after `'NULL'` normalization.
- **Near-Duplicates (`62` retained rows flagged):** Verified `df_cleaned["is_near_duplicate"].sum() == 62` across `30` unique `(created_at, title, description)` combinations differing in status/comments/sub-category.

### 4.3 Verification of All 4,090 Standardized or Recovered Values

Exact audited breakdown matching `reports/before_after_comparison.csv` (`4,090`) and `reports/cleaning_log.csv`:

| Operation | Column | Count | Verification |
|---|---|---:|---|
| Recover missing lookup value | `ward_title` | 32 | Deterministic 1-to-1 `ward_id` lookup (198 keys, 0 ambiguous) |
| Recover missing lookup value | `sub_category_title` | 18 | Deterministic unambiguous `sub_category_id` lookup |
| Recover missing lookup value | `category_id` | 32 | Deterministic unambiguous `sub_category_id` lookup |
| Recover missing lookup value | `category_title` | 32 | Deterministic unambiguous `sub_category_id` lookup |
| Recover missing lookup value | `civic_agency_title` | 36 | Modal lookup by `civic_agency_id` (each ID's dominant canonical acronym) |
| Standardize civic agency names | `civic_agency_title` | 116 | Config dictionary mapping (`Bruhat Bengaluru Mahanagara Palike` → `BBMP`, etc.) |
| Standardize category names | `category_title` | 870 | Config dictionary mapping (`Street lighting` → `Streetlights`, etc.) |
| Standardize sub-category names | `sub_category_title` | 2,338 | Config dictionary mapping (`Wrong parking` → `Wrong Parking`, etc.) |
| Standardize status values | `complaint_status_title` | 0 | All 6 status titles already canonical |
| Fill unrecoverable missing category | `civic_agency_title` | 616 | Explicit `'Unknown'` where `civic_agency_id` was missing |
| **Total Standardized / Recovered** | | **4,090** | **Exact match** |

### 4.4 Missing-Value Integrity (Zero Fabrication)

- **Raw missing cells:** `8,581` across 7 columns (`address`: `7,193`, `civic_agency_title`: `655`, `civic_agency_id`: `619`, `ward_title`: `32`, `category_id`: `32`, `category_title`: `32`, `sub_category_title`: `18`).
- **Missing cells inside 33 rejected duplicates:** `30` `address`, `3` `civic_agency_id`, `3` `civic_agency_title`.
- **Cleaned missing cells (original 17 columns):** `7,779` (`address`: `7,163` [44.66%] and `civic_agency_id`: `616` [3.84%]). Neither IDs nor optional street addresses were fabricated. All 4 flag columns (`is_near_duplicate`, `is_comment_outlier`, `is_address_missing`, `is_suspect_text`) have `0` nulls.

### 4.5 Date Parsing Verification

- Raw `created_at` mixes `6,405` hyphenated (`M-D-YYYY`) and `9,666` slash-delimited (`M/D/YYYY`) timestamps (`16,071` total).
- Parsing with `dayfirst=False` (`format="mixed"`) yields `0` `NaT` values and **0 chronological inversions** across the dataset (`2019-01-01 06:33:00` to `2022-07-31 20:08:00`), whereas `dayfirst=True` introduces **79 chronological inversions**.

---

## 5. Known Limitations & Minor Discrepancies Observed

1. **Before vs. After Near-Duplicate Count (`58` vs. `62`):** In `src/profiling.py`, `compute_duplicate_analysis` masks out `~trimmed.duplicated(keep=False)` when computing `near_duplicate_non_exact_involved_rows`. On the raw dataset, 4 rows belonged to both exact-duplicate pairs and near-duplicate groups and were excluded before deduplication (`58`), whereas after removing the 33 extra copies, all `62` remaining rows in near-duplicate groups are counted.
2. **Inconsistent Category Count (`3,328` before vs. `3,324` standardized):** `4` of the `3,328` raw variant values were inside the `33` exact duplicate rows removed before category standardization.
3. **Whitespace Metric Scope (`34` vs. `2,848`):** `src/profiling.py` counts leading/trailing whitespace and `\xa0` (`34` values), while `normalize_text_columns` in `src/cleaning.py` also collapses repeated internal spaces and newlines (`2,848` modified values logged). `README.md` Section 9 cites `34` values.
4. **Stale Saved Path in `01_data_understanding.ipynb`:** Pre-existing saved cell output in `notebooks/01_data_understanding.ipynb` (Cell 3) displays the earlier folder name `bengaluru-civic-data-cleaning-pipeline/data/raw/civic_complaints.csv` (the code itself uses dynamic `load_config()` and executes cleanly against the current path).
5. **Unverified Fallback Path in `config.yaml` / `README.md`:** `../raw/bengaluru_civic_complaints_raw.csv` does not exist on disk in the parent directory; the primary `data/raw/civic_complaints.csv` is present and used. `README.md` Section 7 also names the root folder `bengaluru-civic-data-cleaning-pipeline/`.
6. **Dataset Schema Constraints:** No unique `complaint_id` primary key or `resolved_at` timestamp exists in the raw source extract.

---

## 6. Remaining Improvements (Future Recommendations)

1. Re-save `notebooks/01_data_understanding.ipynb` and `notebooks/04_cleaning_validation.ipynb` after a fresh run if you want saved cell outputs to reflect the current root directory name and latest timestamps (optional; code is already portable).
2. Align `README.md` Section 4/7/9 notes (root folder name, local fallback path note, and `34` leading/trailing vs `2,848` total whitespace/internal-space cleanups).
3. Consider clarifying the `58` vs `62` near-duplicate overlap behavior in `src/profiling.py` (`~trimmed.duplicated(keep="first")` instead of `keep=False` if counting unique post-dedup rows pre-cleaning).
4. Add a GitHub Actions workflow (`.github/workflows/ci.yml`) to run `pytest -v` automatically on push/PR.
