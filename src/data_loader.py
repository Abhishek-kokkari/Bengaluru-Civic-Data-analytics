"""Memory-conscious CSV loading, encoding detection, and Parquet I/O utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator
import pandas as pd

from src.config import PipelineConfig


def inspect_file_metadata(file_path: Path) -> dict[str, object]:
    """Return file size and basic metadata without loading the dataset into memory."""
    if not file_path.exists():
        raise FileNotFoundError(f"Input file does not exist: {file_path}")
    size_bytes = file_path.stat().st_size
    if size_bytes == 0:
        raise ValueError(f"Input file is empty: {file_path}")
    return {
        "file_path": str(file_path),
        "file_name": file_path.name,
        "size_bytes": size_bytes,
        "size_mb": round(size_bytes / (1024 * 1024), 4),
    }


def detect_file_encoding(
    file_path: Path,
    candidate_encodings: list[str] | None = None,
    chunk_bytes: int = 1024 * 1024,
) -> str:
    """Detect a valid character encoding by streaming the file in fixed-size byte chunks."""
    candidates = candidate_encodings or ["utf-8-sig", "utf-8", "cp1252", "latin-1"]
    for enc in candidates:
        try:
            with open(file_path, "r", encoding=enc, errors="strict") as fh:
                while fh.read(chunk_bytes):
                    pass
            return enc
        except UnicodeDecodeError:
            continue
    return "latin-1"


def inspect_csv_columns(file_path: Path, encoding: str) -> list[str]:
    """Read only the header row of a CSV file to verify column names."""
    header_df = pd.read_csv(file_path, nrows=0, encoding=encoding)
    return list(header_df.columns)


def validate_input_schema(columns: list[str], expected_columns: list[str]) -> None:
    """Ensure all expected columns exist in the input file."""
    missing = [col for col in expected_columns if col not in columns]
    if missing:
        raise ValueError(f"Input dataset is missing expected columns: {missing}")


def iter_raw_chunks(
    file_path: Path,
    encoding: str,
    chunk_size: int = 50_000,
) -> Iterator[pd.DataFrame]:
    """Yield raw string chunks from a CSV without auto-coercing missing tokens."""
    reader = pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False,
        encoding=encoding,
        chunksize=chunk_size,
    )
    for chunk in reader:
        yield chunk


def load_raw_dataset(
    config: PipelineConfig,
    file_path: Path | None = None,
    use_chunks_above_mb: float = 25.0,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Load the raw CSV safely, preserving original tokens like 'NULL' for profiling."""
    target = file_path or config.resolve_raw_input()
    meta = inspect_file_metadata(target)
    encoding = detect_file_encoding(target, config.preferred_encodings)
    columns = inspect_csv_columns(target, encoding)
    if config.expected_columns:
        validate_input_schema(columns, config.expected_columns)

    meta["encoding"] = encoding
    meta["columns"] = columns

    if float(meta["size_mb"]) > use_chunks_above_mb:
        chunks = list(iter_raw_chunks(target, encoding=encoding, chunk_size=config.chunk_size))
        df = pd.concat(chunks, ignore_index=True)
        meta["load_mode"] = "chunked"
    else:
        df = pd.read_csv(
            target,
            dtype=str,
            keep_default_na=False,
            encoding=encoding,
        )
        meta["load_mode"] = "single_pass"

    meta["rows_loaded"] = len(df)
    meta["columns_loaded"] = len(df.columns)
    return df, meta


def save_parquet(df: pd.DataFrame, output_path: Path) -> None:
    """Persist a DataFrame to Apache Parquet using PyArrow."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path, engine="pyarrow", index=False)


def load_parquet(input_path: Path) -> pd.DataFrame:
    """Load a Parquet dataset using PyArrow."""
    return pd.read_parquet(input_path, engine="pyarrow")
