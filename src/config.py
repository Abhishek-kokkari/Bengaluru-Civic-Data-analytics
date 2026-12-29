"""Configuration loader and path resolution for the cleaning pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class PipelineConfig:
    """Typed configuration container loaded from config.yaml."""

    project_root: Path
    raw_data_path: Path
    fallback_raw_data_path: Path
    interim_parquet_path: Path
    cleaned_csv_path: Path
    cleaned_parquet_path: Path
    rejected_csv_path: Path
    reports_dir: Path
    before_dir: Path
    after_dir: Path
    visualizations_dir: Path
    cleaning_log_path: Path
    rows_dropped_summary_path: Path
    before_after_comparison_path: Path
    html_report_path: Path

    preferred_encodings: list[str] = field(default_factory=list)
    chunk_size: int = 50_000
    null_tokens: list[str] = field(default_factory=list)

    expected_columns: list[str] = field(default_factory=list)
    id_columns: list[str] = field(default_factory=list)
    date_columns: list[str] = field(default_factory=list)
    numeric_columns: list[str] = field(default_factory=list)
    categorical_columns: list[str] = field(default_factory=list)
    text_columns: list[str] = field(default_factory=list)
    critical_non_null_columns: list[str] = field(default_factory=list)

    dayfirst: bool = False
    date_output_format: str = "%Y-%m-%d %H:%M:%S"
    min_valid_year: int = 2015
    max_valid_year: int = 2026

    latitude_min: float = 12.5
    latitude_max: float = 13.5
    longitude_min: float = 77.0
    longitude_max: float = 78.2
    comment_count_min: int = 0
    ward_id_min: int = 1
    ward_id_max: int = 250
    valid_statuses: list[str] = field(default_factory=list)

    unknown_label: str = "Unknown"
    comment_outlier_quantile: float = 0.99
    near_duplicate_subset: list[str] = field(default_factory=list)
    civic_agency_title_map: dict[str, str] = field(default_factory=dict)
    category_title_map: dict[str, str] = field(default_factory=dict)
    sub_category_title_map: dict[str, str] = field(default_factory=dict)
    status_title_map: dict[str, str] = field(default_factory=dict)

    def resolve_raw_input(self) -> Path:
        """Return an existing raw dataset path (primary or configured fallback)."""
        if self.raw_data_path.exists():
            return self.raw_data_path
        if self.fallback_raw_data_path.exists():
            return self.fallback_raw_data_path
        raise FileNotFoundError(
            f"Raw dataset not found at '{self.raw_data_path}' or '{self.fallback_raw_data_path}'."
        )

    def ensure_directories(self) -> None:
        """Create required output directories if they do not already exist."""
        dirs = [
            self.interim_parquet_path.parent,
            self.cleaned_csv_path.parent,
            self.rejected_csv_path.parent,
            self.reports_dir,
            self.before_dir,
            self.after_dir,
            self.visualizations_dir,
        ]
        for directory in dirs:
            directory.mkdir(parents=True, exist_ok=True)


def _resolve(root: Path, relative_or_abs: str) -> Path:
    p = Path(relative_or_abs)
    return p if p.is_absolute() else (root / p).resolve()


def load_config(config_path: str | Path | None = None, project_root: Path | None = None) -> PipelineConfig:
    """Load pipeline configuration from YAML and resolve paths relative to project root."""
    root = (project_root or PROJECT_ROOT).resolve()
    cfg_file = Path(config_path) if config_path else (root / "config.yaml")
    with open(cfg_file, "r", encoding="utf-8") as fh:
        raw: dict[str, Any] = yaml.safe_load(fh)

    paths = raw["paths"]
    ing = raw["ingestion"]
    sch = raw["schema"]
    dt = raw["date_parsing"]
    bounds = raw["validation_bounds"]
    rules = raw["cleaning_rules"]

    return PipelineConfig(
        project_root=root,
        raw_data_path=_resolve(root, paths["raw_data"]),
        fallback_raw_data_path=_resolve(root, paths["fallback_raw_data"]),
        interim_parquet_path=_resolve(root, paths["interim_parquet"]),
        cleaned_csv_path=_resolve(root, paths["cleaned_csv"]),
        cleaned_parquet_path=_resolve(root, paths["cleaned_parquet"]),
        rejected_csv_path=_resolve(root, paths["rejected_csv"]),
        reports_dir=_resolve(root, paths["reports_dir"]),
        before_dir=_resolve(root, paths["before_dir"]),
        after_dir=_resolve(root, paths["after_dir"]),
        visualizations_dir=_resolve(root, paths["visualizations_dir"]),
        cleaning_log_path=_resolve(root, paths["cleaning_log"]),
        rows_dropped_summary_path=_resolve(root, paths["rows_dropped_summary"]),
        before_after_comparison_path=_resolve(root, paths["before_after_comparison"]),
        html_report_path=_resolve(root, paths["html_report"]),
        preferred_encodings=list(ing.get("preferred_encodings", ["utf-8-sig", "utf-8", "cp1252", "latin-1"])),
        chunk_size=int(ing.get("chunk_size", 50_000)),
        null_tokens=list(ing.get("null_tokens", ["", "NULL"])),
        expected_columns=list(sch.get("expected_columns", [])),
        id_columns=list(sch.get("id_columns", [])),
        date_columns=list(sch.get("date_columns", [])),
        numeric_columns=list(sch.get("numeric_columns", [])),
        categorical_columns=list(sch.get("categorical_columns", [])),
        text_columns=list(sch.get("text_columns", [])),
        critical_non_null_columns=list(sch.get("critical_non_null_columns", [])),
        dayfirst=bool(dt.get("dayfirst", False)),
        date_output_format=str(dt.get("output_format", "%Y-%m-%d %H:%M:%S")),
        min_valid_year=int(dt.get("min_valid_year", 2015)),
        max_valid_year=int(dt.get("max_valid_year", 2026)),
        latitude_min=float(bounds.get("latitude_min", 12.5)),
        latitude_max=float(bounds.get("latitude_max", 13.5)),
        longitude_min=float(bounds.get("longitude_min", 77.0)),
        longitude_max=float(bounds.get("longitude_max", 78.2)),
        comment_count_min=int(bounds.get("comment_count_min", 0)),
        ward_id_min=int(bounds.get("ward_id_min", 1)),
        ward_id_max=int(bounds.get("ward_id_max", 250)),
        valid_statuses=list(bounds.get("valid_statuses", [])),
        unknown_label=str(rules.get("unknown_label", "Unknown")),
        comment_outlier_quantile=float(rules.get("comment_outlier_quantile", 0.99)),
        near_duplicate_subset=list(rules.get("near_duplicate_subset", [])),
        civic_agency_title_map=dict(rules.get("civic_agency_title_map", {})),
        category_title_map=dict(rules.get("category_title_map", {})),
        sub_category_title_map=dict(rules.get("sub_category_title_map", {})),
        status_title_map=dict(rules.get("status_title_map", {})),
    )
