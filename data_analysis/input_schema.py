from __future__ import annotations

import csv
import re
from io import StringIO
from typing import BinaryIO

import numpy as np
import pandas as pd


ID_COLUMN = "2_Respondent Serial Number"
PRODUCT_COLUMN = "4_Leg"
LONG_COLUMNS = ("1_Study", ID_COLUMN, "3_Day", PRODUCT_COLUMN, "5_Dqs", "6_Value")
DAY_COLUMN_PATTERN = re.compile(r"^Day\d+_.+")
INVALID_EXCEL_TEXT = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\uFFFE\uFFFF]")


def validate_analysis_dataframe(data: pd.DataFrame) -> pd.DataFrame:
    required_prefix = [ID_COLUMN, PRODUCT_COLUMN]
    actual = list(data.columns)
    if actual[:2] != required_prefix or len(actual) < 3:
        raise ValueError(
            "Analysis data must start with the respondent ID and product columns "
            f"{required_prefix}, followed by at least one DQ metric."
        )

    metric_columns = actual[2:]
    invalid_day_columns = [
        column for column in metric_columns if DAY_COLUMN_PATTERN.fullmatch(column) is None
    ]
    if invalid_day_columns:
        raise ValueError(
            "Analysis DQ columns must use the Day{number}_{DQ_name} convention: "
            f"{invalid_day_columns}"
        )

    if data.empty:
        raise ValueError("Analysis input must contain at least one data row.")

    for column in (ID_COLUMN, PRODUCT_COLUMN):
        values = data[column]
        if values.isna().any() or values.astype(str).str.strip().eq("").any():
            raise ValueError(f"Raw input column '{column}' contains blank values.")

    for column in metric_columns:
        _numeric_scores(data[column])

    return data


def _numeric_scores(values: pd.Series) -> pd.Series:
    values = values.replace(r"^\s*$", np.nan, regex=True)
    numeric = pd.to_numeric(values, errors="coerce").astype(float)
    if (values.notna() & ~np.isfinite(numeric)).any():
        raise ValueError(f"Column '{values.name}' must contain finite numbers or blank scores.")
    return numeric


def _read_csv(source: BinaryIO) -> pd.DataFrame:
    """Parse UTF-8 CSV without inferring respondent IDs or discarding literal labels."""
    try:
        reader = csv.reader(StringIO(source.read().decode("utf-8-sig"), newline=""), strict=True)
        columns = next(reader, [])
        if not columns or "" in columns or len(columns) != len(set(columns)):
            raise ValueError("CSV must have a nonempty header with unique, nonblank column names.")
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(columns):
                raise ValueError(f"CSV line {reader.line_num} does not match the header column count.")
            rows.append(row)
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError("Input must be a valid UTF-8 CSV file.") from exc
    if any(len(value) > 32767 or INVALID_EXCEL_TEXT.search(value) for row in [columns, *rows] for value in row):
        raise ValueError("CSV contains text that cannot be represented in Excel.")
    return pd.DataFrame(rows, columns=columns, dtype="string")


def _long_to_wide(data: pd.DataFrame) -> pd.DataFrame:
    missing = set(LONG_COLUMNS) - set(data.columns)
    if missing:
        raise ValueError(f"Missing long-format columns: {', '.join(sorted(missing))}.")
    if data.empty:
        raise ValueError("Analysis input must contain at least one data row.")

    long_data = data.loc[:, list(LONG_COLUMNS)].copy()
    for column in LONG_COLUMNS[:-1]:
        values = long_data[column].str.strip()
        if values.isna().any() or values.eq("").any():
            raise ValueError(f"Column '{column}' must not be blank.")
        long_data[column] = values
    if long_data["1_Study"].nunique() != 1:
        raise ValueError("Long-format analysis requires exactly one study per file.")
    if not long_data["3_Day"].str.fullmatch(r"[0-9]{1,9}").all():
        raise ValueError("Column '3_Day' must contain nonnegative integers of at most 9 digits.")

    days = long_data["3_Day"].astype(int).astype(str)
    long_data["_metric"] = "Day" + days + "_" + long_data["5_Dqs"]
    if long_data["_metric"].str.len().max() > 32767:
        raise ValueError("A derived metric name is too long for Excel.")
    keys = [ID_COLUMN, PRODUCT_COLUMN]
    if long_data[keys].drop_duplicates().shape[0] * long_data["_metric"].nunique() > 1_000_000:
        raise ValueError("Long-format data expands to more than 1,000,000 analysis cells.")

    long_data["6_Value"] = _numeric_scores(long_data["6_Value"])
    return long_data.groupby([*keys, "_metric"])["6_Value"].mean().unstack().reset_index().rename_axis(None, axis=1)


def read_analysis_csv(source: BinaryIO) -> pd.DataFrame:
    """Read either CSV layout and return validated respondent/product rows."""
    data = _read_csv(source)
    if "1_Study" in data:
        data = _long_to_wide(data)
    validate_analysis_dataframe(data)
    for column in (ID_COLUMN, PRODUCT_COLUMN):
        data[column] = data[column].str.strip()
    return data