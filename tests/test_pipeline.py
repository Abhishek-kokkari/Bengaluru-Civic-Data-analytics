"""End-to-end integration and reproducibility tests using synthetic CSV data."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from main import execute_pipeline
from src.config import load_config


def _write_synthetic_csv(path: Path) -> None:
    rows = [
        {
            "created_at": "1-1-2019 06:33",
            "ward_id": "22",
            "title": "Road encroachment",
            "description": "Private building encroachment",
            "sub_category_id": "162",
            "civic_agency_id": "10",
            "location": "Hebbal, Bengaluru",
            "address": "NULL",
            "latitude": "13.0318",
            "longitude": "77.6054",
            "ward_title": "Vishwanath Nagenahalli",
            "category_id": "382",
            "category_title": "Community Infrastructure and Services",
            "sub_category_title": "Government Land/Property Encroachment",
            "civic_agency_title": "BBMP",
            "complaint_status_title": "Resolved",
            "comment_count": "6",
        },
        # Exact duplicate
        {
            "created_at": "1-1-2019 06:33",
            "ward_id": "22",
            "title": "Road encroachment",
            "description": "Private building encroachment",
            "sub_category_id": "162",
            "civic_agency_id": "10",
            "location": "Hebbal, Bengaluru",
            "address": "NULL",
            "latitude": "13.0318",
            "longitude": "77.6054",
            "ward_title": "Vishwanath Nagenahalli",
            "category_id": "382",
            "category_title": "Community Infrastructure and Services",
            "sub_category_title": "Government Land/Property Encroachment",
            "civic_agency_title": "BBMP",
            "complaint_status_title": "Resolved",
            "comment_count": "6",
        },
        # Different date format + missing lookup fields + cp1252 quote
        {
            "created_at": "1/18/2019 11:20",
            "ward_id": "22",
            "title": "Streetlight’s bulb fused",
            "description": "Dark street\xa0near bus stop",
            "sub_category_id": "62",
            "civic_agency_id": "NULL",
            "location": "Hebbal, Bengaluru",
            "address": "Bus Stop",
            "latitude": "13.0300",
            "longitude": "77.6040",
            "ward_title": "NULL",
            "category_id": "470",
            "category_title": "Street lighting",
            "sub_category_title": "Maintenance/Repair Of Streetlights",
            "civic_agency_title": "NULL",
            "complaint_status_title": "Open",
            "comment_count": "1",
        },
    ]
    pd.DataFrame(rows).to_csv(path, index=False, encoding="cp1252")


def _configure_temp_pipeline(tmp_path: Path):
    cfg = load_config()
    raw_csv = tmp_path / "raw.csv"
    _write_synthetic_csv(raw_csv)

    cfg.raw_data_path = raw_csv
    cfg.fallback_raw_data_path = raw_csv
    cfg.interim_parquet_path = tmp_path / "interim" / "inter.parquet"
    cfg.cleaned_csv_path = tmp_path / "cleaned" / "cleaned.csv"
    cfg.cleaned_parquet_path = tmp_path / "cleaned" / "cleaned.parquet"
    cfg.rejected_csv_path = tmp_path / "rejected" / "rejected.csv"
    cfg.reports_dir = tmp_path / "reports"
    cfg.before_dir = tmp_path / "reports" / "before"
    cfg.after_dir = tmp_path / "reports" / "after"
    cfg.visualizations_dir = tmp_path / "reports" / "visualizations"
    cfg.cleaning_log_path = tmp_path / "reports" / "cleaning_log.csv"
    cfg.rows_dropped_summary_path = tmp_path / "reports" / "rows_dropped_summary.csv"
    cfg.before_after_comparison_path = tmp_path / "reports" / "before_after_comparison.csv"
    cfg.html_report_path = tmp_path / "reports" / "data_quality_report.html"
    return cfg


def test_pipeline_end_to_end_and_reproducible_rerun(tmp_path: Path):
    cfg = _configure_temp_pipeline(tmp_path)

    res1 = execute_pipeline(cfg)
    assert res1["all_passed"] is True
    assert res1["stats"]["original_rows"] == 3
    assert res1["stats"]["retained_rows"] == 2
    assert res1["stats"]["rejected_rows"] == 1
    assert cfg.html_report_path.exists()
    assert cfg.cleaned_parquet_path.exists()

    # Re-run to verify no duplicate appending or drift
    res2 = execute_pipeline(cfg)
    assert res2["all_passed"] is True
    cleaned_df = pd.read_csv(cfg.cleaned_csv_path)
    rejected_df = pd.read_csv(cfg.rejected_csv_path)
    assert len(cleaned_df) == 2
    assert len(rejected_df) == 1
    assert cleaned_df.loc[1, "ward_title"] == "Vishwanath Nagenahalli"
    assert cleaned_df.loc[1, "civic_agency_title"] == "Unknown"
    assert cleaned_df.loc[1, "category_title"] == "Streetlights"
