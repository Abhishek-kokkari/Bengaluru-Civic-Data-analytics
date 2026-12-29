"""Dataset profiling utilities for before- and after-cleaning assessments."""

from __future__ import annotations

from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

from src.config import PipelineConfig


def _missing_mask(series: pd.Series, null_tokens: set[str]) -> pd.Series:
    """Identify true nulls and literal missing-value string tokens."""
    if pd.api.types.is_string_dtype(series) or series.dtype == object:
        stripped = series.astype("string").str.strip()
        return series.isna() | stripped.isin(null_tokens)
    return series.isna()


def compute_missing_values_table(df: pd.DataFrame, null_tokens: list[str]) -> pd.DataFrame:
    """Compute per-column missing counts and percentages."""
    tokens = set(null_tokens)
    total_rows = len(df)
    records: list[dict[str, object]] = []
    for col in df.columns:
        mask = _missing_mask(df[col], tokens)
        missing_count = int(mask.sum())
        pct = round((missing_count / total_rows * 100.0) if total_rows else 0.0, 4)
        records.append(
            {
                "column": col,
                "dtype": str(df[col].dtype),
                "total_rows": total_rows,
                "missing_count": missing_count,
                "missing_percentage": pct,
                "non_missing_count": total_rows - missing_count,
            }
        )
    return pd.DataFrame(records)


def compute_duplicate_analysis(
    df: pd.DataFrame,
    near_dup_subset: list[str],
    null_tokens: list[str],
) -> pd.DataFrame:
    """Compute exact, whitespace-trimmed, and near-duplicate counts."""
    exact_extra = int(df.duplicated(keep="first").sum())
    exact_involved = int(df.duplicated(keep=False).sum())

    # Trimmed comparison across string-like columns without copying numeric columns needlessly
    trimmed = df.copy()
    for col in trimmed.columns:
        if pd.api.types.is_string_dtype(trimmed[col]) or trimmed[col].dtype == object:
            trimmed[col] = trimmed[col].astype("string").str.strip()
    trimmed_extra = int(trimmed.duplicated(keep="first").sum())

    near_extra = 0
    near_involved = 0
    valid_subset = [c for c in near_dup_subset if c in df.columns]
    if valid_subset:
        near_extra = int(trimmed.duplicated(subset=valid_subset, keep="first").sum()) - trimmed_extra
        near_involved = int(
            (trimmed.duplicated(subset=valid_subset, keep=False) & ~trimmed.duplicated(keep=False)).sum()
        )

    rows = [
        {"metric": "exact_duplicate_extra_rows", "count": exact_extra},
        {"metric": "exact_duplicate_all_involved_rows", "count": exact_involved},
        {"metric": "whitespace_trimmed_duplicate_extra_rows", "count": trimmed_extra},
        {"metric": "near_duplicate_extra_rows", "count": max(0, near_extra)},
        {"metric": "near_duplicate_non_exact_involved_rows", "count": max(0, near_involved)},
    ]
    return pd.DataFrame(rows)


def compute_category_analysis(df: pd.DataFrame, cols: list[str], null_tokens: list[str]) -> pd.DataFrame:
    """Summarize category frequencies and unique value counts using DuckDB when available."""
    tokens = set(null_tokens)
    records: list[dict[str, object]] = []
    con = duckdb.connect(database=":memory:")
    try:
        for col in cols:
            if col not in df.columns:
                continue
            vc = df[col].astype("string").fillna("<MISSING>").value_counts()
            for val, cnt in vc.items():
                is_miss = val == "<MISSING>" or str(val).strip() in tokens
                records.append(
                    {
                        "column": col,
                        "value": val,
                        "count": int(cnt),
                        "percentage": round(int(cnt) / len(df) * 100.0, 4) if len(df) else 0.0,
                        "is_missing_token": bool(is_miss),
                    }
                )
    finally:
        con.close()
    return pd.DataFrame(records)


def compute_overview_table(df: pd.DataFrame, stage: str, null_tokens: list[str]) -> pd.DataFrame:
    """Compute column-level overview: dtype, unique count, missing count, memory bytes."""
    tokens = set(null_tokens)
    mem_series = df.memory_usage(deep=True)
    rows: list[dict[str, object]] = []
    for col in df.columns:
        s = df[col]
        miss_cnt = int(_missing_mask(s, tokens).sum())
        rows.append(
            {
                "stage": stage,
                "column": col,
                "dtype": str(s.dtype),
                "unique_values": int(s.nunique(dropna=True)),
                "missing_count": miss_cnt,
                "missing_percentage": round(miss_cnt / len(df) * 100.0, 4) if len(df) else 0.0,
                "memory_bytes": int(mem_series.get(col, 0)),
            }
        )
    return pd.DataFrame(rows)


def compute_invalid_and_inconsistent_counts(
    df: pd.DataFrame,
    config: PipelineConfig,
    is_raw: bool,
) -> dict[str, int]:
    """Count invalid dates, out-of-range numerics, whitespace issues, and unstandardized categories."""
    tokens = set(config.null_tokens)

    # 1. Invalid dates
    if is_raw:
        s_date = df["created_at"].astype("string").str.strip()
        non_miss_date = s_date[~s_date.isin(tokens) & s_date.notna()]
        parsed_dt = pd.to_datetime(non_miss_date, dayfirst=config.dayfirst, format="mixed", errors="coerce")
        invalid_dates = int(
            parsed_dt.isna().sum()
            + (
                (parsed_dt.dt.year < config.min_valid_year)
                | (parsed_dt.dt.year > config.max_valid_year)
            ).sum()
        )
        # Mixed separator styles in raw strings
        has_dash = int(non_miss_date.str.contains("-", regex=False).sum())
        has_slash = int(non_miss_date.str.contains("/", regex=False).sum())
        mixed_date_formats = min(has_dash, has_slash) if (has_dash > 0 and has_slash > 0) else 0
    else:
        dt_series = pd.to_datetime(df["created_at"], errors="coerce")
        invalid_dates = int(
            dt_series.isna().sum()
            + (
                (dt_series.dt.year < config.min_valid_year)
                | (dt_series.dt.year > config.max_valid_year)
            ).sum()
        )
        mixed_date_formats = 0

    # 2. Numeric bounds
    lat = pd.to_numeric(df["latitude"].replace(list(tokens), np.nan) if is_raw else df["latitude"], errors="coerce")
    lon = pd.to_numeric(df["longitude"].replace(list(tokens), np.nan) if is_raw else df["longitude"], errors="coerce")
    cc = pd.to_numeric(df["comment_count"].replace(list(tokens), np.nan) if is_raw else df["comment_count"], errors="coerce")
    wid = pd.to_numeric(df["ward_id"].replace(list(tokens), np.nan) if is_raw else df["ward_id"], errors="coerce")

    invalid_coords = int(
        lat.isna().sum()
        + lon.isna().sum()
        + ((lat < config.latitude_min) | (lat > config.latitude_max)).sum()
        + ((lon < config.longitude_min) | (lon > config.longitude_max)).sum()
    )
    invalid_comments = int(cc.isna().sum() + (cc < config.comment_count_min).sum())
    invalid_ward_ids = int(wid.isna().sum() + ((wid < config.ward_id_min) | (wid > config.ward_id_max)).sum())

    # 3. Inconsistent categories / agencies / sub-categories
    inconsistent_cats = 0
    for col, mapping in [
        ("civic_agency_title", config.civic_agency_title_map),
        ("category_title", config.category_title_map),
        ("sub_category_title", config.sub_category_title_map),
    ]:
        if col in df.columns:
            vals = df[col].astype("string").str.strip()
            inconsistent_cats += int(vals.isin(mapping.keys()).sum())

    # 4. Leading/trailing whitespace or non-breaking spaces in text/categorical cols
    whitespace_issues = 0
    for col in df.columns:
        if pd.api.types.is_string_dtype(df[col]) or df[col].dtype == object:
            s = df[col].dropna().astype(str)
            ws = (s != s.str.strip()) | s.str.contains("\xa0", regex=False)
            whitespace_issues += int(ws.sum())

    return {
        "invalid_dates": invalid_dates,
        "mixed_date_format_rows": mixed_date_formats,
        "invalid_coordinates": invalid_coords,
        "invalid_comment_counts": invalid_comments,
        "invalid_ward_ids": invalid_ward_ids,
        "inconsistent_category_values": inconsistent_cats,
        "whitespace_or_nbsp_values": whitespace_issues,
    }


def generate_quality_summary(
    df: pd.DataFrame,
    config: PipelineConfig,
    stage: str,
    output_dir: Path,
    is_raw: bool,
) -> dict[str, object]:
    """Generate and save all profiling CSVs for a given stage ('before' or 'after')."""
    output_dir.mkdir(parents=True, exist_ok=True)
    null_tokens = config.null_tokens if is_raw else []

    overview_df = compute_overview_table(df, stage=stage, null_tokens=null_tokens)
    missing_df = compute_missing_values_table(df, null_tokens=null_tokens)
    dup_df = compute_duplicate_analysis(df, config.near_duplicate_subset, null_tokens=null_tokens)
    cat_cols = [c for c in ["complaint_status_title", "civic_agency_title", "category_title"] if c in df.columns]
    cat_df = compute_category_analysis(df, cat_cols, null_tokens=null_tokens)
    issue_counts = compute_invalid_and_inconsistent_counts(df, config=config, is_raw=is_raw)

    total_rows = len(df)
    total_cols = len(df.columns)
    total_missing_cells = int(missing_df["missing_count"].sum())
    exact_dups = int(dup_df.loc[dup_df["metric"] == "exact_duplicate_extra_rows", "count"].iloc[0])
    near_dups = int(dup_df.loc[dup_df["metric"] == "near_duplicate_non_exact_involved_rows", "count"].iloc[0])
    memory_mb = round(float(df.memory_usage(deep=True).sum()) / (1024 * 1024), 4)

    summary_rows = [
        {"metric": "stage", "value": stage},
        {"metric": "total_rows", "value": total_rows},
        {"metric": "total_columns", "value": total_cols},
        {"metric": "total_missing_cells", "value": total_missing_cells},
        {"metric": "columns_with_missing_values", "value": int((missing_df["missing_count"] > 0).sum())},
        {"metric": "exact_duplicate_rows", "value": exact_dups},
        {"metric": "near_duplicate_involved_rows", "value": near_dups},
        {"metric": "invalid_dates", "value": issue_counts["invalid_dates"]},
        {"metric": "mixed_date_format_rows", "value": issue_counts["mixed_date_format_rows"]},
        {"metric": "invalid_coordinates", "value": issue_counts["invalid_coordinates"]},
        {"metric": "invalid_comment_counts", "value": issue_counts["invalid_comment_counts"]},
        {"metric": "invalid_ward_ids", "value": issue_counts["invalid_ward_ids"]},
        {"metric": "inconsistent_category_values", "value": issue_counts["inconsistent_category_values"]},
        {"metric": "whitespace_or_nbsp_values", "value": issue_counts["whitespace_or_nbsp_values"]},
        {"metric": "memory_usage_mb", "value": memory_mb},
    ]
    summary_df = pd.DataFrame(summary_rows)

    overview_df.to_csv(output_dir / "data_overview.csv", index=False, encoding="utf-8")
    missing_df.to_csv(output_dir / "missing_values.csv", index=False, encoding="utf-8")
    dup_df.to_csv(output_dir / "duplicate_analysis.csv", index=False, encoding="utf-8")
    if stage == "before":
        cat_df.to_csv(output_dir / "category_analysis.csv", index=False, encoding="utf-8")
    summary_df.to_csv(output_dir / "data_quality_summary.csv", index=False, encoding="utf-8")

    return {row["metric"]: row["value"] for row in summary_rows}
