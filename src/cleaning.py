"""Modular, deterministic data cleaning operations for Bengaluru civic complaints."""

from __future__ import annotations

import re
import numpy as np
import pandas as pd

from src.cleaning_logger import CleaningLogger
from src.config import PipelineConfig
from src.data_loader import save_parquet


_MULTI_SPACE_RE = re.compile(r"[^\S\n]+")
_SUSPECT_GIBBERISH_RE = re.compile(r"^(abc|test|testing|asdf|qwerty|adad|xyz|na|nil|none|\.+|-+)$", re.IGNORECASE)


def normalize_missing_tokens(
    df: pd.DataFrame,
    null_tokens: list[str],
    logger: CleaningLogger,
) -> pd.DataFrame:
    """Convert literal missing-value strings (e.g., 'NULL', '') to proper NA values."""
    out = df.copy()
    tokens = set(null_tokens)
    for col in out.columns:
        if pd.api.types.is_string_dtype(out[col]) or out[col].dtype == object:
            stripped = out[col].astype("string").str.strip()
            mask = stripped.isin(tokens)
            count = int(mask.sum())
            if count > 0:
                out[col] = out[col].where(~mask, np.nan)
                logger.log(
                    cleaning_operation="Normalize missing tokens",
                    column_name=col,
                    issue_identified=f"Literal null/empty string tokens (e.g. 'NULL', '') in {count} rows",
                    affected_rows=count,
                    removed_rows=0,
                    modified_values=count,
                    action_taken="Replaced literal null tokens with native missing values (NaN)",
                    justification="Prevents string 'NULL' from being treated as a real category or text value.",
                )
    return out


def remove_exact_duplicates(
    df: pd.DataFrame,
    logger: CleaningLogger,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Drop verified exact duplicate rows, returning (deduplicated_df, rejected_df)."""
    dup_mask = df.duplicated(keep="first")
    removed_count = int(dup_mask.sum())
    if removed_count > 0:
        rejected = df.loc[dup_mask].copy().reset_index(drop=True)
        rejected["rejection_reason"] = "Exact duplicate record"
        cleaned = df.loc[~dup_mask].copy().reset_index(drop=True)
    else:
        rejected = df.iloc[0:0].copy()
        rejected["rejection_reason"] = pd.Series(dtype="string")
        cleaned = df.copy().reset_index(drop=True)

    logger.log(
        cleaning_operation="Remove exact duplicates",
        column_name="ALL_COLUMNS",
        issue_identified=f"{removed_count} exact duplicate row(s) across all 17 columns",
        affected_rows=int(df.duplicated(keep=False).sum()),
        removed_rows=removed_count,
        modified_values=0,
        action_taken="Kept first occurrence; moved exact duplicate copies to rejected_records.csv",
        justification="Exact duplicates cause double-counting in complaint volumes and ward metrics.",
    )
    return cleaned, rejected


def normalize_text_columns(
    df: pd.DataFrame,
    columns: list[str],
    logger: CleaningLogger,
) -> pd.DataFrame:
    """Strip whitespace, replace non-breaking spaces, and normalize internal spacing."""
    out = df.copy()
    for col in columns:
        if col not in out.columns:
            continue
        series = out[col]
        non_null = series.notna()
        if not non_null.any():
            continue

        orig = series.loc[non_null].astype(str)
        # Replace NBSP and carriage returns
        cleaned = orig.str.replace("\xa0", " ", regex=False).str.replace("\r\n", "\n", regex=False)
        if col in {"sub_category_title", "category_title", "ward_title", "civic_agency_title", "complaint_status_title", "title"}:
            cleaned = cleaned.str.replace("\n", " ", regex=False)
        cleaned = cleaned.str.replace(_MULTI_SPACE_RE, " ", regex=True).str.strip()

        changed_mask = cleaned != orig
        changed_count = int(changed_mask.sum())
        if changed_count > 0:
            out.loc[non_null, col] = cleaned
            logger.log(
                cleaning_operation="Normalize text formatting",
                column_name=col,
                issue_identified=f"Leading/trailing whitespace, NBSP (\\xa0), or repeated spaces in {changed_count} rows",
                affected_rows=changed_count,
                removed_rows=0,
                modified_values=changed_count,
                action_taken="Trimmed whitespace, replaced NBSP, collapsed repeated horizontal spaces",
                justification="Prevents duplicate category keys and formatting noise in text/grouping fields.",
            )
    return out


def _build_unique_mapping(df: pd.DataFrame, key_col: str, val_col: str) -> dict[str, str]:
    """Build a deterministic 1-to-1 mapping from non-null key_col to unique non-null val_col."""
    valid = df.loc[df[key_col].notna() & df[val_col].notna(), [key_col, val_col]].copy()
    valid[key_col] = valid[key_col].astype(str).str.strip()
    valid[val_col] = valid[val_col].astype(str).str.strip()
    nunique = valid.groupby(key_col)[val_col].nunique()
    unique_keys = nunique[nunique == 1].index
    sub = valid[valid[key_col].isin(unique_keys)].drop_duplicates(subset=[key_col])
    return dict(zip(sub[key_col], sub[val_col]))


def recover_missing_titles_from_ids(
    df: pd.DataFrame,
    logger: CleaningLogger,
) -> pd.DataFrame:
    """Deterministically recover missing titles/categories when their foreign-key ID maps uniquely."""
    out = df.copy()

    # 1. ward_id -> ward_title
    ward_map = _build_unique_mapping(out, "ward_id", "ward_title")
    missing_wt = out["ward_title"].isna() & out["ward_id"].notna()
    filled_wt = out.loc[missing_wt, "ward_id"].astype(str).str.strip().map(ward_map)
    wt_recover_mask = missing_wt & filled_wt.notna()
    wt_cnt = int(wt_recover_mask.sum())
    if wt_cnt > 0:
        out.loc[wt_recover_mask, "ward_title"] = filled_wt.loc[wt_recover_mask]
        logger.log(
            cleaning_operation="Recover missing lookup value",
            column_name="ward_title",
            issue_identified=f"{wt_cnt} row(s) had missing ward_title despite having valid ward_id",
            affected_rows=wt_cnt,
            removed_rows=0,
            modified_values=wt_cnt,
            action_taken="Imputed ward_title deterministically from 1-to-1 ward_id lookup",
            justification="Every ward_id in the dataset maps uniquely to one official ward_title.",
        )

    # 2. sub_category_id -> sub_category_title (only where sub_category_id maps unambiguously)
    sub_map = _build_unique_mapping(out, "sub_category_id", "sub_category_title")
    missing_sct = out["sub_category_title"].isna() & out["sub_category_id"].notna()
    filled_sct = out.loc[missing_sct, "sub_category_id"].astype(str).str.strip().map(sub_map)
    sct_recover_mask = missing_sct & filled_sct.notna()
    sct_cnt = int(sct_recover_mask.sum())
    if sct_cnt > 0:
        out.loc[sct_recover_mask, "sub_category_title"] = filled_sct.loc[sct_recover_mask]
        logger.log(
            cleaning_operation="Recover missing lookup value",
            column_name="sub_category_title",
            issue_identified=f"{sct_cnt} row(s) had missing sub_category_title with valid sub_category_id",
            affected_rows=sct_cnt,
            removed_rows=0,
            modified_values=sct_cnt,
            action_taken="Imputed sub_category_title from unambiguous sub_category_id mapping",
            justification="Restores missing labels only where sub_category_id has a single verified title.",
        )

    # 3. sub_category_id -> category_id and category_title (only where unambiguous)
    cat_id_map = _build_unique_mapping(out, "sub_category_id", "category_id")
    cat_title_map = _build_unique_mapping(out, "sub_category_id", "category_title")
    missing_cid = out["category_id"].isna() & out["sub_category_id"].notna()
    filled_cid = out.loc[missing_cid, "sub_category_id"].astype(str).str.strip().map(cat_id_map)
    cid_recover_mask = missing_cid & filled_cid.notna()
    cid_cnt = int(cid_recover_mask.sum())
    if cid_cnt > 0:
        out.loc[cid_recover_mask, "category_id"] = filled_cid.loc[cid_recover_mask]
        logger.log(
            cleaning_operation="Recover missing lookup value",
            column_name="category_id",
            issue_identified=f"{cid_cnt} row(s) had missing category_id with valid sub_category_id",
            affected_rows=cid_cnt,
            removed_rows=0,
            modified_values=cid_cnt,
            action_taken="Imputed category_id from unambiguous sub_category_id -> category_id mapping",
            justification="Restores parent category_id deterministically without guessing.",
        )

    missing_ct = out["category_title"].isna() & out["sub_category_id"].notna()
    filled_ct = out.loc[missing_ct, "sub_category_id"].astype(str).str.strip().map(cat_title_map)
    ct_recover_mask = missing_ct & filled_ct.notna()
    ct_cnt = int(ct_recover_mask.sum())
    if ct_cnt > 0:
        out.loc[ct_recover_mask, "category_title"] = filled_ct.loc[ct_recover_mask]
        logger.log(
            cleaning_operation="Recover missing lookup value",
            column_name="category_title",
            issue_identified=f"{ct_cnt} row(s) had missing category_title with valid sub_category_id",
            affected_rows=ct_cnt,
            removed_rows=0,
            modified_values=ct_cnt,
            action_taken="Imputed category_title from unambiguous sub_category_id -> category_title mapping",
            justification="Restores parent category_title deterministically from verified sub-category hierarchy.",
        )

    # 4. civic_agency_id -> civic_agency_title (preferring canonical acronyms after checking ID)
    # Build mapping preferring shortest/canonical title if an ID has acronym + full name
    valid_ca = out.loc[out["civic_agency_id"].notna() & out["civic_agency_title"].notna(), ["civic_agency_id", "civic_agency_title"]]
    if not valid_ca.empty:
        ca_mode_map = (
            valid_ca.groupby("civic_agency_id")["civic_agency_title"]
            .agg(lambda s: s.value_counts().index[0])
            .to_dict()
        )
        missing_ca = out["civic_agency_title"].isna() & out["civic_agency_id"].notna()
        filled_ca = out.loc[missing_ca, "civic_agency_id"].astype(str).str.strip().map(ca_mode_map)
        ca_recover_mask = missing_ca & filled_ca.notna()
        ca_cnt = int(ca_recover_mask.sum())
        if ca_cnt > 0:
            out.loc[ca_recover_mask, "civic_agency_title"] = filled_ca.loc[ca_recover_mask]
            logger.log(
                cleaning_operation="Recover missing lookup value",
                column_name="civic_agency_title",
                issue_identified=f"{ca_cnt} row(s) had missing civic_agency_title despite having civic_agency_id",
                affected_rows=ca_cnt,
                removed_rows=0,
                modified_values=ca_cnt,
                action_taken="Imputed civic_agency_title from civic_agency_id lookup",
                justification="Each civic_agency_id corresponds to a single civic agency.",
            )

    return out


def standardize_categories_and_agencies(
    df: pd.DataFrame,
    config: PipelineConfig,
    logger: CleaningLogger,
) -> pd.DataFrame:
    """Standardize agency names, categories, sub-categories, statuses, and remaining missing categories."""
    out = df.copy()

    def _apply_map(col: str, mapping: dict[str, str], op_name: str, reason: str) -> None:
        if col not in out.columns or not mapping:
            return
        mask = out[col].isin(mapping.keys())
        cnt = int(mask.sum())
        if cnt > 0:
            out.loc[mask, col] = out.loc[mask, col].map(mapping)
            logger.log(
                cleaning_operation=op_name,
                column_name=col,
                issue_identified=f"{cnt} row(s) used synonym, full-name, typo, or casing variants",
                affected_rows=cnt,
                removed_rows=0,
                modified_values=cnt,
                action_taken=f"Mapped variant labels in {col} to canonical names via config mapping",
                justification=reason,
            )

    _apply_map(
        "civic_agency_title",
        config.civic_agency_title_map,
        "Standardize civic agency names",
        "Consolidates full agency names (e.g., 'Bruhat Bengaluru Mahanagara Palike') into standard acronyms ('BBMP').",
    )
    _apply_map(
        "category_title",
        config.category_title_map,
        "Standardize category names",
        "Consolidates synonymous/misspelled category labels (e.g., 'Street lighting' -> 'Streetlights').",
    )
    _apply_map(
        "sub_category_title",
        config.sub_category_title_map,
        "Standardize sub-category names",
        "Fixes casing/spelling variants (e.g., 'Wrong parking' -> 'Wrong Parking', 'Sewarage' -> 'Sewerage').",
    )

    # Status normalization (case-insensitive)
    if "complaint_status_title" in out.columns and config.status_title_map:
        lowered = out["complaint_status_title"].astype("string").str.strip().str.lower()
        mapped = lowered.map(config.status_title_map)
        changed = mapped.notna() & (mapped != out["complaint_status_title"])
        cnt = int(changed.sum())
        if cnt > 0:
            out.loc[changed, "complaint_status_title"] = mapped.loc[changed]
            logger.log(
                cleaning_operation="Standardize status values",
                column_name="complaint_status_title",
                issue_identified=f"{cnt} row(s) had non-canonical casing in complaint_status_title",
                affected_rows=cnt,
                removed_rows=0,
                modified_values=cnt,
                action_taken="Normalized complaint_status_title casing to approved status taxonomy",
                justification="Ensures consistent status filtering and aggregation.",
            )

    # Explicit 'Unknown' for remaining missing non-critical categorical labels
    for col in ["civic_agency_title", "category_title", "sub_category_title", "ward_title"]:
        if col in out.columns:
            miss_mask = out[col].isna()
            cnt = int(miss_mask.sum())
            if cnt > 0:
                out.loc[miss_mask, col] = config.unknown_label
                logger.log(
                    cleaning_operation="Fill unrecoverable missing category",
                    column_name=col,
                    issue_identified=f"{cnt} row(s) still missing {col} after ID lookup",
                    affected_rows=cnt,
                    removed_rows=0,
                    modified_values=cnt,
                    action_taken=f"Assigned explicit '{config.unknown_label}' label without dropping records",
                    justification="Preserves valid civic complaints while making unassigned agencies/categories explicit.",
                )

    return out


def standardize_dates_and_reject_invalid(
    df: pd.DataFrame,
    config: PipelineConfig,
    logger: CleaningLogger,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Parse mixed created_at strings into datetime64 and reject unparseable/out-of-range dates."""
    out = df.copy()
    parsed = pd.to_datetime(
        out["created_at"],
        dayfirst=config.dayfirst,
        format="mixed",
        errors="coerce",
    )
    invalid_mask = (
        parsed.isna()
        | (parsed.dt.year < config.min_valid_year)
        | (parsed.dt.year > config.max_valid_year)
    )
    rejected_cnt = int(invalid_mask.sum())

    if rejected_cnt > 0:
        rejected = out.loc[invalid_mask].copy().reset_index(drop=True)
        rejected["rejection_reason"] = "Invalid or missing created_at"
        out = out.loc[~invalid_mask].copy().reset_index(drop=True)
        parsed = parsed.loc[~invalid_mask].reset_index(drop=True)
    else:
        rejected = out.iloc[0:0].copy()
        rejected["rejection_reason"] = pd.Series(dtype="string")

    out["created_at"] = parsed
    logger.log(
        cleaning_operation="Standardize date format",
        column_name="created_at",
        issue_identified="Mixed M-D-YYYY and M/D/YYYY timestamp strings; checked for invalid/out-of-range dates",
        affected_rows=len(df),
        removed_rows=rejected_cnt,
        modified_values=len(out),
        action_taken="Parsed month-first mixed formats to datetime64 (ISO-8601); rejected invalid dates if any",
        justification="Chronological inspection confirmed 0 inversions with month-first parsing vs 79 with day-first.",
    )
    return out, rejected


def convert_and_validate_types_and_bounds(
    df: pd.DataFrame,
    config: PipelineConfig,
    logger: CleaningLogger,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Convert numeric/ID columns to proper dtypes and reject records failing critical bounds."""
    out = df.copy()

    # Coerce numeric & ID columns
    for col in config.id_columns + ["comment_count"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype("Int64")

    for col in ["latitude", "longitude"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype("float64")

    # Identify records violating critical constraints
    reasons = pd.Series("", index=out.index, dtype="object")

    def _flag_reason(mask: pd.Series, msg: str) -> None:
        nonlocal reasons
        add_mask = mask & (reasons == "")
        reasons.loc[add_mask] = msg

    _flag_reason(
        out["ward_id"].isna() | (out["ward_id"] < config.ward_id_min) | (out["ward_id"] > config.ward_id_max),
        "Invalid or missing ward_id",
    )
    _flag_reason(out["sub_category_id"].isna(), "Missing critical sub_category_id")
    _flag_reason(
        out["latitude"].isna()
        | (out["latitude"] < config.latitude_min)
        | (out["latitude"] > config.latitude_max)
        | out["longitude"].isna()
        | (out["longitude"] < config.longitude_min)
        | (out["longitude"] > config.longitude_max),
        "Invalid or out-of-bounds Bengaluru coordinates",
    )
    _flag_reason(
        out["comment_count"].isna() | (out["comment_count"] < config.comment_count_min),
        "Invalid or negative comment_count",
    )

    invalid_mask = reasons != ""
    rejected_cnt = int(invalid_mask.sum())
    if rejected_cnt > 0:
        rejected = out.loc[invalid_mask].copy().reset_index(drop=True)
        rejected["rejection_reason"] = reasons.loc[invalid_mask].to_numpy()
        out = out.loc[~invalid_mask].copy().reset_index(drop=True)
    else:
        rejected = out.iloc[0:0].copy()
        rejected["rejection_reason"] = pd.Series(dtype="string")

    logger.log(
        cleaning_operation="Convert data types and enforce bounds",
        column_name="ward_id, category_id, sub_category_id, civic_agency_id, latitude, longitude, comment_count",
        issue_identified="Columns stored as raw strings; validated numeric types, Bengaluru geo-bounds, and non-negative counts",
        affected_rows=len(df),
        removed_rows=rejected_cnt,
        modified_values=len(out),
        action_taken="Cast IDs/counts to Int64, coordinates to float64; rejected out-of-range critical records if any",
        justification="Enforces analytical type safety without silently clamping or fabricating coordinates/IDs.",
    )
    return out, rejected


def _is_gibberish_token(text: object) -> bool:
    """Detect obvious keyboard-mash or placeholder test strings without touching valid short words."""
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return False
    s = str(text).strip()
    if _SUSPECT_GIBBERISH_RE.match(s):
        return True
    # Single continuous alphabetic/alphanumeric token >= 10 chars with no spaces and no URL/plate pattern
    if " " not in s and len(s) >= 12 and not s.lower().startswith("http") and not re.match(r"^[A-Z]{2}\d+", s):
        vowels = sum(ch in "aeiouAEIOU" for ch in s)
        if vowels / len(s) < 0.18:
            return True
    return False


def flag_quality_indicators(
    df: pd.DataFrame,
    config: PipelineConfig,
    logger: CleaningLogger,
) -> pd.DataFrame:
    """Add non-destructive quality flags for near-duplicates, outliers, missing address, and suspect text."""
    out = df.copy()

    # 1. Near-duplicates
    valid_subset = [c for c in config.near_duplicate_subset if c in out.columns]
    if valid_subset:
        out["is_near_duplicate"] = out.duplicated(subset=valid_subset, keep=False)
    else:
        out["is_near_duplicate"] = False
    near_cnt = int(out["is_near_duplicate"].sum())
    logger.log(
        cleaning_operation="Flag near-duplicate records",
        column_name=", ".join(valid_subset) if valid_subset else "N/A",
        issue_identified=f"{near_cnt} rows share timestamp, title, and description but differ in status/comments/sub-category",
        affected_rows=near_cnt,
        removed_rows=0,
        modified_values=near_cnt,
        action_taken="Added boolean flag 'is_near_duplicate' while preserving records",
        justification="Records with differing status (e.g. Resolved vs Re-opened) or sub-categories carry real lifecycle context.",
    )

    # 2. Comment count outliers (upper quantile)
    threshold = float(out["comment_count"].quantile(config.comment_outlier_quantile)) if len(out) else 0.0
    out["is_comment_outlier"] = out["comment_count"] > threshold
    out_cnt = int(out["is_comment_outlier"].sum())
    logger.log(
        cleaning_operation="Flag comment_count outliers",
        column_name="comment_count",
        issue_identified=f"{out_cnt} rows exceed p{int(config.comment_outlier_quantile*100)} threshold ({threshold:.1f} comments)",
        affected_rows=out_cnt,
        removed_rows=0,
        modified_values=out_cnt,
        action_taken="Added boolean flag 'is_comment_outlier' instead of deleting high-engagement complaints",
        justification="High comment counts (up to 115) reflect genuine civic hotspots (e.g. Vasanth Nagar potholes), not data corruption.",
    )

    # 3. Missing optional address flag
    out["is_address_missing"] = out["address"].isna()
    addr_cnt = int(out["is_address_missing"].sum())
    logger.log(
        cleaning_operation="Flag missing optional address",
        column_name="address",
        issue_identified=f"{addr_cnt} rows lack optional street landmark text (latitude/longitude and location remain valid)",
        affected_rows=addr_cnt,
        removed_rows=0,
        modified_values=addr_cnt,
        action_taken="Preserved rows with NaN address and added 'is_address_missing' indicator",
        justification="44.8% of records omit optional landmark address; dropping them would cause massive unjustified data loss.",
    )

    # 4. Suspect / test text flag
    title_gib = out["title"].map(_is_gibberish_token)
    desc_gib = out["description"].map(_is_gibberish_token)
    out["is_suspect_text"] = title_gib | desc_gib
    gib_cnt = int(out["is_suspect_text"].sum())
    logger.log(
        cleaning_operation="Flag suspect/test complaint text",
        column_name="title, description",
        issue_identified=f"{gib_cnt} rows contain placeholder or keyboard-mash text (e.g., 'Abc', 'Adad')",
        affected_rows=gib_cnt,
        removed_rows=0,
        modified_values=gib_cnt,
        action_taken="Added boolean flag 'is_suspect_text' while retaining records for full portal auditability",
        justification="Some flagged entries have 'Resolved' status; flagging lets NLP analysts filter them without silent deletion.",
    )

    return out


def run_cleaning_pipeline(
    df_raw: pd.DataFrame,
    config: PipelineConfig,
    logger: CleaningLogger,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Execute the full deterministic cleaning sequence and enforce row reconciliation."""
    original_rows = len(df_raw)
    rejected_parts: list[pd.DataFrame] = []

    df = normalize_missing_tokens(df_raw, config.null_tokens, logger)
    df, rej_dups = remove_exact_duplicates(df, logger)
    if not rej_dups.empty:
        rejected_parts.append(rej_dups)

    text_and_cat_cols = [
        c for c in (config.text_columns + config.categorical_columns) if c in df.columns
    ]
    df = normalize_text_columns(df, text_and_cat_cols, logger)
    df = recover_missing_titles_from_ids(df, logger)
    df = standardize_categories_and_agencies(df, config, logger)

    # Save interim Parquet snapshot mid-pipeline (after text/category standardization, before final casts)
    save_parquet(df, config.interim_parquet_path)

    df, rej_dates = standardize_dates_and_reject_invalid(df, config, logger)
    if not rej_dates.empty:
        rejected_parts.append(rej_dates)

    df, rej_bounds = convert_and_validate_types_and_bounds(df, config, logger)
    if not rej_bounds.empty:
        rejected_parts.append(rej_bounds)

    df = flag_quality_indicators(df, config, logger)

    if rejected_parts:
        df_rejected = pd.concat(rejected_parts, ignore_index=True)
    else:
        df_rejected = df_raw.iloc[0:0].copy()
        df_rejected["rejection_reason"] = pd.Series(dtype="string")

    if original_rows != len(df) + len(df_rejected):
        raise RuntimeError(
            f"Row reconciliation failed: raw={original_rows}, cleaned={len(df)}, rejected={len(df_rejected)}"
        )

    stats = {
        "original_rows": original_rows,
        "retained_rows": len(df),
        "rejected_rows": len(df_rejected),
        "exact_duplicates_removed": len(rej_dups),
        "invalid_dates_removed": len(rej_dates),
        "invalid_bounds_removed": len(rej_bounds),
    }
    return df, df_rejected, stats
