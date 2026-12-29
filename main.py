"""Single-command entry point for the Bengaluru Civic Complaints cleaning pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.cleaning import run_cleaning_pipeline
from src.cleaning_logger import CleaningLogger
from src.config import PipelineConfig, load_config
from src.data_loader import load_raw_dataset, save_parquet
from src.profiling import generate_quality_summary
from src.reporting import (
    build_before_after_comparison,
    build_rows_dropped_summary,
    generate_html_report,
)
from src.validation import save_validation_summary, validate_cleaned_dataset
from src.visualization import generate_visualizations


def execute_pipeline(config: PipelineConfig | None = None) -> dict[str, object]:
    """Run the full 14-step reproducible cleaning, validation, and reporting pipeline."""
    cfg = config or load_config()
    cfg.ensure_directories()

    print("[1/14] Checking raw dataset availability...")
    raw_path = cfg.resolve_raw_input()
    print(f"       Found raw file: {raw_path}")

    print("[2/14] Loading raw dataset (original file remains read-only)...")
    df_raw, raw_meta = load_raw_dataset(cfg, file_path=raw_path)
    print(f"       Loaded {len(df_raw):,} rows x {len(df_raw.columns)} columns ({raw_meta['encoding']})")

    print("[3/14] Generating before-cleaning data quality profile...")
    before_summary = generate_quality_summary(
        df_raw, config=cfg, stage="before", output_dir=cfg.before_dir, is_raw=True
    )
    before_missing = __import__("pandas").read_csv(cfg.before_dir / "missing_values.csv")

    print("[4/14] Initializing cleaning audit logger & applying cleaning rules...")
    logger = CleaningLogger()

    print("[5/14] Cleaning dataset and saving intermediate Parquet snapshot...")
    df_cleaned, df_rejected, stats = run_cleaning_pipeline(df_raw, config=cfg, logger=logger)

    print("[6/14] Writing cleaning audit log...")
    cleaning_log_df = logger.save(cfg.cleaning_log_path)

    print("[7/14] Saving rejected records and dropped-row summary...")
    df_rejected.to_csv(cfg.rejected_csv_path, index=False, encoding="utf-8")
    dropped_df = build_rows_dropped_summary(df_rejected)
    dropped_df.to_csv(cfg.rows_dropped_summary_path, index=False, encoding="utf-8")

    print("[8/14] Saving cleaned dataset (CSV and Parquet)...")
    df_csv = df_cleaned.copy()
    df_csv["created_at"] = df_csv["created_at"].dt.strftime(cfg.date_output_format)
    df_csv.to_csv(cfg.cleaned_csv_path, index=False, encoding="utf-8")
    save_parquet(df_cleaned, cfg.cleaned_parquet_path)

    print("[9/14] Running automated data validation checks...")
    all_passed, validation_df = validate_cleaned_dataset(df_raw, df_cleaned, df_rejected, cfg)
    save_validation_summary(validation_df, cfg.after_dir / "validation_summary.csv")

    print("[10/14] Generating after-cleaning data quality profile...")
    after_summary = generate_quality_summary(
        df_cleaned, config=cfg, stage="after", output_dir=cfg.after_dir, is_raw=False
    )
    after_missing = __import__("pandas").read_csv(cfg.after_dir / "missing_values.csv")

    print("[11/14] Generating before-and-after comparison report...")
    comparison_df = build_before_after_comparison(
        before_summary=before_summary,
        after_summary=after_summary,
        before_missing=before_missing,
        after_missing=after_missing,
        cleaning_log=cleaning_log_df,
        stats=stats,
    )
    comparison_df.to_csv(cfg.before_after_comparison_path, index=False, encoding="utf-8")

    print("[12/14] Generating visualizations...")
    chart_files = generate_visualizations(
        df_cleaned=df_cleaned,
        before_missing=before_missing,
        after_missing=after_missing,
        before_summary=before_summary,
        after_summary=after_summary,
        dropped_summary=dropped_df,
        output_dir=cfg.visualizations_dir,
    )

    print("[13/14] Generating HTML data quality report...")
    html_path = generate_html_report(
        config=cfg,
        raw_meta=raw_meta,
        before_summary=before_summary,
        after_summary=after_summary,
        before_missing=before_missing,
        after_missing=after_missing,
        comparison_df=comparison_df,
        dropped_df=dropped_df,
        cleaning_log_df=cleaning_log_df,
        validation_df=validation_df,
        all_passed=all_passed,
        chart_files=chart_files,
    )

    print("[14/14] Execution summary:")
    print(f"       Original rows : {stats['original_rows']:,}")
    print(f"       Retained rows : {stats['retained_rows']:,}")
    print(f"       Rejected rows : {stats['rejected_rows']:,}")
    print(f"       Validation    : {'PASSED' if all_passed else 'FAILED'}")
    print(f"       HTML Report   : {html_path}")

    return {
        "stats": stats,
        "all_passed": all_passed,
        "html_report": str(html_path),
        "charts": chart_files,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Bengaluru Civic Complaints data cleaning pipeline.")
    parser.add_argument("--config", type=Path, default=None, help="Optional path to custom config.yaml")
    args = parser.parse_args()

    cfg = load_config(config_path=args.config)
    result = execute_pipeline(cfg)
    return 0 if result["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
