"""Unit tests for automated validation checks and dropped-row reconciliation."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.cleaning import run_cleaning_pipeline
from src.cleaning_logger import CleaningLogger
from src.config import load_config
from src.reporting import build_rows_dropped_summary
from src.validation import validate_cleaned_dataset


def _synthetic_raw() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "created_at": "1-1-2019 06:33",
                "ward_id": "22",
                "title": "Broken streetlight",
                "description": "Pole 4 not working",
                "sub_category_id": "62",
                "civic_agency_id": "10",
                "location": "Hebbal, Bengaluru",
                "address": "NULL",
                "latitude": "13.0318",
                "longitude": "77.6054",
                "ward_title": "Vishwanath Nagenahalli",
                "category_id": "470",
                "category_title": "Street lighting",
                "sub_category_title": "Maintenance/Repair Of Streetlights",
                "civic_agency_title": "BBMP",
                "complaint_status_title": "Open",
                "comment_count": "2",
            },
            {
                "created_at": "1-1-2019 06:33",
                "ward_id": "22",
                "title": "Broken streetlight",
                "description": "Pole 4 not working",
                "sub_category_id": "62",
                "civic_agency_id": "10",
                "location": "Hebbal, Bengaluru",
                "address": "NULL",
                "latitude": "13.0318",
                "longitude": "77.6054",
                "ward_title": "Vishwanath Nagenahalli",
                "category_id": "470",
                "category_title": "Street lighting",
                "sub_category_title": "Maintenance/Repair Of Streetlights",
                "civic_agency_title": "BBMP",
                "complaint_status_title": "Open",
                "comment_count": "2",
            },
            {
                "created_at": "1/20/2019 09:00",
                "ward_id": "22",
                "title": "Bad road",
                "description": "Needs repair",
                "sub_category_id": "67",
                "civic_agency_id": "10",
                "location": "Hebbal, Bengaluru",
                "address": "Near park",
                "latitude": "13.0320",
                "longitude": "77.6060",
                "ward_title": "Vishwanath Nagenahalli",
                "category_id": "15",
                "category_title": "Mobility - Roads, Footpaths and Infrastructure",
                "sub_category_title": "Tarring Or Asphalting Of Existing Road",
                "civic_agency_title": "Bruhat Bengaluru Mahanagara Palike",
                "complaint_status_title": "Resolved",
                "comment_count": "5",
            },
        ],
        dtype=str,
    )


def test_validation_passes_on_properly_cleaned_data(tmp_path: Path):
    cfg = load_config()
    cfg.interim_parquet_path = tmp_path / "interim.parquet"
    df_raw = _synthetic_raw()
    logger = CleaningLogger()
    df_cleaned, df_rejected, _ = run_cleaning_pipeline(df_raw, cfg, logger)

    passed, summary = validate_cleaned_dataset(df_raw, df_cleaned, df_rejected, cfg)
    assert passed is True
    assert bool(summary["passed"].all()) is True

    dropped = build_rows_dropped_summary(df_rejected)
    total_rejected = int(dropped.loc[dropped["Reason"] == "Total unique rejected records", "Records Removed"].iloc[0])
    assert total_rejected == 1
    assert len(df_raw) == len(df_cleaned) + total_rejected


def test_validation_catches_injected_duplicate(tmp_path: Path):
    cfg = load_config()
    cfg.interim_parquet_path = tmp_path / "interim.parquet"
    df_raw = _synthetic_raw()
    logger = CleaningLogger()
    df_cleaned, df_rejected, _ = run_cleaning_pipeline(df_raw, cfg, logger)

    corrupted = pd.concat([df_cleaned, df_cleaned.iloc[[0]]], ignore_index=True)
    passed, summary = validate_cleaned_dataset(df_raw, corrupted, df_rejected, cfg)
    assert passed is False
    dup_row = summary.loc[summary["check_name"] == "no_exact_duplicates", "passed"].iloc[0]
    assert bool(dup_row) is False
