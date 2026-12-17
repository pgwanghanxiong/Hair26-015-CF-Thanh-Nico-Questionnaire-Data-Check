from __future__ import annotations

from enum import Enum
from io import BytesIO
from math import comb
from typing import BinaryIO

import pandas as pd

from .algorithms import independent, mixed, paired
from .input_schema import ID_COLUMN, PRODUCT_COLUMN, read_analysis_csv, validate_analysis_dataframe


class ExperimentType(str, Enum):
    INDEPENDENT = "independent"
    PAIRED = "paired"
    MIXED = "mixed"


ALGORITHM_BY_TYPE = {
    ExperimentType.INDEPENDENT: independent.run_significance_analysis,
    ExperimentType.PAIRED: paired.run_significance_analysis,
    ExperimentType.MIXED: mixed.run_significance_analysis,
}


def detect_experiment_type(data: pd.DataFrame) -> ExperimentType:
    """Determine experiment type by counting unique products per subject ID."""
    validate_analysis_dataframe(data)
    product_count_by_id = data[PRODUCT_COLUMN].astype("string").str.strip().groupby(data[ID_COLUMN]).nunique()
    max_products_per_subject = int(product_count_by_id.max())

    if max_products_per_subject <= 1:
        return ExperimentType.INDEPENDENT
    if max_products_per_subject == 2:
        return ExperimentType.PAIRED
    return ExperimentType.MIXED


def create_description_statistics(data: pd.DataFrame) -> pd.DataFrame:
    """Create unified description statistics output: question x product mean."""
    validate_analysis_dataframe(data)
    product_col = PRODUCT_COLUMN
    dq_cols = list(data.columns[2:])

    long_df = data[[product_col] + dq_cols].melt(
        id_vars=[product_col],
        value_vars=dq_cols,
        var_name="question",
        value_name="value",
    )

    long_df["value"] = pd.to_numeric(long_df["value"], errors="coerce")

    summary = long_df.pivot_table(
        index="question",
        columns=product_col,
        values="value",
        aggfunc="mean",
        dropna=False,
    )
    return summary.reset_index(allow_duplicates=True).rename_axis(None, axis=1)


def analyze_csv(source: BinaryIO) -> tuple[ExperimentType, bytes]:
    """Read questionnaire CSV, select the existing statistical method, and return an XLSX."""
    raw = read_analysis_csv(source)
    products = raw[PRODUCT_COLUMN].nunique()
    if products < 2:
        raise ValueError("Analysis requires at least two products in '4_Leg'.")
    # ponytail: synchronous pairwise analysis; use a background job if larger reports are needed.
    if comb(products, 2) * (len(raw.columns) - 2) > 10_000:
        raise ValueError("Analysis supports up to 10,000 product-pair and metric combinations.")

    experiment_type = detect_experiment_type(raw)
    description = create_description_statistics(raw)
    significance = ALGORITHM_BY_TYPE[experiment_type](raw)
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        description.to_excel(writer, sheet_name="descriptive_statistics", index=False)
        significance.to_excel(writer, sheet_name="significance_tests", index=False)
        for sheet in writer.sheets.values():
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.data_type in {"f", "e"}:
                        cell.data_type = "s"  # Uploaded labels are text, not Excel formulas or error cells.
    return experiment_type, output.getvalue()
