"""Structured audit logger for every cleaning operation."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd


@dataclass
class CleaningLogEntry:
    """Single documented cleaning action with counts and justification."""

    timestamp: str
    cleaning_operation: str
    column_name: str
    issue_identified: str
    affected_rows: int
    removed_rows: int
    modified_values: int
    action_taken: str
    justification: str


class CleaningLogger:
    """Collects cleaning log entries in memory and exports them cleanly to CSV."""

    def __init__(self) -> None:
        self._entries: list[CleaningLogEntry] = []

    def log(
        self,
        cleaning_operation: str,
        column_name: str,
        issue_identified: str,
        affected_rows: int,
        removed_rows: int,
        modified_values: int,
        action_taken: str,
        justification: str,
    ) -> None:
        """Append one cleaning operation record with an ISO-8601 UTC timestamp."""
        entry = CleaningLogEntry(
            timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            cleaning_operation=cleaning_operation,
            column_name=column_name,
            issue_identified=issue_identified,
            affected_rows=int(affected_rows),
            removed_rows=int(removed_rows),
            modified_values=int(modified_values),
            action_taken=action_taken,
            justification=justification,
        )
        self._entries.append(entry)

    def to_dataframe(self) -> pd.DataFrame:
        """Return all logged operations as a DataFrame."""
        columns = [
            "timestamp",
            "cleaning_operation",
            "column_name",
            "issue_identified",
            "affected_rows",
            "removed_rows",
            "modified_values",
            "action_taken",
            "justification",
        ]
        if not self._entries:
            return pd.DataFrame(columns=columns)
        return pd.DataFrame([asdict(entry) for entry in self._entries], columns=columns)

    def save(self, output_path: Path) -> pd.DataFrame:
        """Write cleaning log to CSV, replacing any previous run's file."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df = self.to_dataframe()
        df.to_csv(output_path, index=False, encoding="utf-8")
        return df
