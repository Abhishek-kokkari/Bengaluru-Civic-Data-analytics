"""Unit tests for modular cleaning transformations."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import pytest

from src.cleaning import (
    convert_and_validate_types_and_bounds,
    flag_quality_indicators,
    normalize_missing_tokens,
    normalize_text_columns,
    recover_missing_titles_from_ids,
    remove_exact_duplicates,
    run_cleaning_pipeline,
    standardize_categories_and_agencies,
    standardize_dates_and_reject_invalid,
)
from src.cleaning_logger import CleaningLogger
from src.config import load_config


@pytest.fixture
def cfg(tmp_path: Path):
    base_cfg = load_config()
    base_cfg.interim_parquet_path = tmp_path / "interim.parquet"
    return base_cfg


def _sample_df() -> pd.DataFrame:
    rows = [
        {
            "created_at": "1-2-2019 08:30",
            "ward_id": "10",
            "title": "Pothole  on road\xa0",
            "description": "Large pothole near junction",
            "sub_category_id": "56",
            "civic_agency_id": "10",
            "location": "Bengaluru",
            "address": "NULL",
            "latitude": "12.9716",
            "longitude": "77.5946",
            "ward_title": "Ward Ten",
            "category_id": "15",
            "category_title": "Street lighting",
            "sub_category_title": "2A- Require New Footpath\n",
            "civic_agency_title": "Bruhat Bengaluru Mahanagara Palike",
            "complaint_status_title": "Open",
            "comment_count": "3",
        },
        # Exact duplicate of row 0
        {
            "created_at": "1-2-2019 08:30",
            "ward_id": "10",
            "title": "Pothole  on road\xa0",
            "description": "Large pothole near junction",
            "sub_category_id": "56",
            "civic_agency_id": "10",
            "location": "Bengaluru",
            "address": "NULL",
            "latitude": "12.9716",
            "longitude": "77.5946",
            "ward_title": "Ward Ten",
            "category_id": "15",
            "category_title": "Street lighting",
            "sub_category_title": "2A- Require New Footpath\n",
            "civic_agency_title": "Bruhat Bengaluru Mahanagara Palike",
            "complaint_status_title": "Open",
            "comment_count": "3",
        },
        # Missing ward_title, category_id, category_title, sub_category_title, civic_agency_title recoverable via IDs
        {
            "created_at": "1/15/2019 14:05",
            "ward_id": "10",
            "title": "Waterlogging on street",
            "description": "Flooding after rain",
            "sub_category_id": "56",
            "civic_agency_id": "NULL",
            "location": "Bengaluru",
            "address": "Main Rd",
            "latitude": "12.9800",
            "longitude": "77.6000",
            "ward_title": "NULL",
            "category_id": "NULL",
            "category_title": "NULL",
            "sub_category_title": "NULL",
            "civic_agency_title": "NULL",
            "complaint_status_title": "resolved",
            "comment_count": "0",
        },
    ]
    return pd.DataFrame(rows, dtype=str)


def test_normalize_missing_tokens_and_exact_duplicates(cfg):
    logger = CleaningLogger()
    df = normalize_missing_tokens(_sample_df(), cfg.null_tokens, logger)
    assert df.loc[0, "address"] is not df.loc[0, "address"] or pd.isna(df.loc[0, "address"])
    dedup, rej = remove_exact_duplicates(df, logger)
    assert len(dedup) == 2
    assert len(rej) == 1
    assert rej["rejection_reason"].iloc[0] == "Exact duplicate record"


def test_text_normalization_lookup_recovery_and_standardization(cfg):
    logger = CleaningLogger()
    df = normalize_missing_tokens(_sample_df(), cfg.null_tokens, logger)
    df, _ = remove_exact_duplicates(df, logger)
    df = normalize_text_columns(df, cfg.text_columns + cfg.categorical_columns, logger)
    assert df.loc[0, "title"] == "Pothole on road"
    assert df.loc[0, "sub_category_title"] == "2A- Require New Footpath"

    df = recover_missing_titles_from_ids(df, logger)
    assert df.loc[1, "ward_title"] == "Ward Ten"
    assert df.loc[1, "category_id"] == "15"
    assert df.loc[1, "sub_category_title"] == "2A- Require New Footpath"

    df = standardize_categories_and_agencies(df, cfg, logger)
    assert df.loc[0, "civic_agency_title"] == "BBMP"
    assert df.loc[0, "category_title"] == "Streetlights"
    assert df.loc[1, "civic_agency_title"] == "Unknown"
    assert df.loc[1, "complaint_status_title"] == "Resolved"


def test_mixed_date_parsing_and_invalid_date_rejection(cfg):
    logger = CleaningLogger()
    df = _sample_df().iloc[[0, 2]].copy().reset_index(drop=True)
    df.loc[1, "created_at"] = "not-a-date"
    cleaned, rej = standardize_dates_and_reject_invalid(df, cfg, logger)
    assert len(cleaned) == 1
    assert len(rej) == 1
    assert cleaned.loc[0, "created_at"] == pd.Timestamp("2019-01-02 08:30:00")
    assert rej.loc[0, "rejection_reason"] == "Invalid or missing created_at"


def test_invalid_bounds_and_row_reconciliation(cfg):
    logger = CleaningLogger()
    df = _sample_df()
    # Add invalid coordinate record and suspect gibberish record
    bad_geo = df.iloc[0].to_dict()
    bad_geo["created_at"] = "2-10-2019 10:00"
    bad_geo["latitude"] = "0.0"
    bad_geo["longitude"] = "0.0"
    gib = df.iloc[0].to_dict()
    gib["created_at"] = "2-11-2019 10:00"
    gib["title"] = "Abc"
    gib["description"] = "Aqwertyuioooplkjhfdsazczcvbnm"
    df_full = pd.concat([df, pd.DataFrame([bad_geo, gib])], ignore_index=True)

    cleaned, rejected, stats = run_cleaning_pipeline(df_full, cfg, logger)
    assert stats["original_rows"] == len(df_full)
    assert stats["original_rows"] == stats["retained_rows"] + stats["rejected_rows"]
    assert stats["exact_duplicates_removed"] == 1
    assert stats["invalid_bounds_removed"] == 1
    assert int(cleaned["is_suspect_text"].sum()) == 1
