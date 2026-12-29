"""Automated validation checks for the cleaned Bengaluru civic complaints dataset."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import pandas as pd

from src.config import PipelineConfig


@dataclass
class ValidationCheck:
    """Result of a single validation rule."""

    check_name: str
    passed: bool
    observed_value: str
    expected_rule: str


def validate_cleaned_dataset(
    df_raw: pd.DataFrame,
    df_cleaned: pd.DataFrame,
    df_rejected: pd.DataFrame,
    config: PipelineConfig,
) -> tuple[bool, pd.DataFrame]:
    """Run all schema, reconciliation, domain, and consistency assertions."""
    checks: list[ValidationCheck] = []

    def _add(name: str, passed: bool, observed: object, expected: str) -> None:
        checks.append(
            ValidationCheck(
                check_name=name,
                passed=bool(passed),
                observed_value=str(observed),
                expected_rule=expected,
            )
        )

    # 1. Row reconciliation
    reconciled = len(df_raw) == (len(df_cleaned) + len(df_rejected))
    _add(
        "row_reconciliation",
        reconciled,
        f"raw={len(df_raw)}, cleaned={len(df_cleaned)}, rejected={len(df_rejected)}",
        "raw == cleaned + rejected",
    )

    # 2. No unexpected data loss (non-duplicate rejections <= 10% and cleaned non-empty)
    non_dup_rejected = 0
    if not df_rejected.empty and "rejection_reason" in df_rejected.columns:
        non_dup_rejected = int((df_rejected["rejection_reason"] != "Exact duplicate record").sum())
    non_dup_loss_ratio = (non_dup_rejected / len(df_raw)) if len(df_raw) else 0.0
    retention_ratio = (len(df_cleaned) / len(df_raw)) if len(df_raw) else 1.0
    _add(
        "no_unexpected_data_loss",
        len(df_cleaned) > 0 and non_dup_loss_ratio <= 0.10,
        f"{retention_ratio * 100:.2f}% retained ({non_dup_loss_ratio * 100:.2f}% non-dup rejected)",
        "cleaned non-empty and non-duplicate rejections <= 10.00%",
    )

    # 3. No exact duplicates in cleaned output (excluding pipeline flag columns or across all columns)
    core_cols = [c for c in config.expected_columns if c in df_cleaned.columns]
    exact_dups = int(df_cleaned.duplicated(subset=core_cols).sum())
    _add("no_exact_duplicates", exact_dups == 0, exact_dups, "== 0 exact duplicate rows")

    # 4. Schema consistency (all expected columns present)
    missing_cols = [c for c in config.expected_columns if c not in df_cleaned.columns]
    _add("output_schema_consistent", len(missing_cols) == 0, missing_cols or "All present", "All 17 base columns present")

    # 5. Critical fields non-null
    must_not_be_null = [
        "created_at",
        "ward_id",
        "ward_title",
        "sub_category_id",
        "sub_category_title",
        "category_title",
        "civic_agency_title",
        "complaint_status_title",
        "latitude",
        "longitude",
        "comment_count",
    ]
    null_counts = {c: int(df_cleaned[c].isna().sum()) for c in must_not_be_null if c in df_cleaned.columns}
    total_critical_nulls = sum(null_counts.values())
    _add(
        "critical_fields_non_null",
        total_critical_nulls == 0,
        null_counts,
        "0 nulls in critical identifier/category/geo/date fields",
    )

    # 6. Date validity
    dt_valid = pd.api.types.is_datetime64_any_dtype(df_cleaned["created_at"])
    year_ok = (
        (df_cleaned["created_at"].dt.year >= config.min_valid_year)
        & (df_cleaned["created_at"].dt.year <= config.max_valid_year)
    ).all() if dt_valid and len(df_cleaned) else dt_valid
    _add(
        "valid_datetime_range",
        bool(dt_valid and year_ok),
        f"dtype={df_cleaned['created_at'].dtype}, min={df_cleaned['created_at'].min()}, max={df_cleaned['created_at'].max()}",
        f"datetime64 within [{config.min_valid_year}, {config.max_valid_year}]",
    )

    # 7. Numeric & geographic bounds
    lat_ok = ((df_cleaned["latitude"] >= config.latitude_min) & (df_cleaned["latitude"] <= config.latitude_max)).all()
    lon_ok = ((df_cleaned["longitude"] >= config.longitude_min) & (df_cleaned["longitude"] <= config.longitude_max)).all()
    cc_ok = (df_cleaned["comment_count"] >= config.comment_count_min).all()
    _add(
        "numeric_and_geo_bounds",
        bool(lat_ok and lon_ok and cc_ok),
        f"lat=[{df_cleaned['latitude'].min():.4f},{df_cleaned['latitude'].max():.4f}], lon=[{df_cleaned['longitude'].min():.4f},{df_cleaned['longitude'].max():.4f}], cc_min={df_cleaned['comment_count'].min()}",
        "Bengaluru lat/lon bounds and comment_count >= 0",
    )

    # 8. Status taxonomy
    bad_statuses = set(df_cleaned["complaint_status_title"].unique()) - set(config.valid_statuses)
    _add(
        "approved_status_values",
        len(bad_statuses) == 0,
        sorted(bad_statuses) if bad_statuses else "All valid",
        f"Subset of {config.valid_statuses}",
    )

    # 9. Standardized category/agency mappings applied (no raw unmapped variants left)
    unmapped_left = 0
    for col, mapping in [
        ("civic_agency_title", config.civic_agency_title_map),
        ("category_title", config.category_title_map),
        ("sub_category_title", config.sub_category_title_map),
    ]:
        if col in df_cleaned.columns:
            unmapped_left += int(df_cleaned[col].isin(mapping.keys()).sum())
    _add("categories_standardized", unmapped_left == 0, unmapped_left, "== 0 unmapped variant labels")

    # 10. No leading/trailing whitespace or NBSP in cleaned string fields
    ws_violations = 0
    for col in config.text_columns + config.categorical_columns:
        if col in df_cleaned.columns:
            s = df_cleaned[col].dropna().astype(str)
            ws_violations += int(((s != s.str.strip()) | s.str.contains("\xa0", regex=False)).sum())
    _add("no_whitespace_or_nbsp", ws_violations == 0, ws_violations, "== 0 whitespace/NBSP issues")

    summary_df = pd.DataFrame([vars(c) for c in checks])
    all_passed = bool(summary_df["passed"].all())
    return all_passed, summary_df


def save_validation_summary(summary_df: pd.DataFrame, output_path: Path) -> None:
    """Save validation check results to CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(output_path, index=False, encoding="utf-8")
