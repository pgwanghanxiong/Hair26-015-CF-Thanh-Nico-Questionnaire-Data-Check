# Rule 002：flatliners 校验
# 对同一个 subject + 同day，不同的question的 value 计算标准差；标准差 <n 标记为 flatliners异常。

import math
from numbers import Real

import pandas as pd

from data_check.rule_registry import RuleResult, register_rule

STD_THRESHOLD = 5
IDENTITY_COLUMN = "2_Respondent Serial Number"
DAY_COLUMN = "3_Day"
QUESTION_COLUMN = "5_Dqs"
VALUE_COLUMN = "6_Value"


@register_rule("rule_002")
def check_mean(dataframe: pd.DataFrame) -> RuleResult:
    key_columns = [IDENTITY_COLUMN, DAY_COLUMN, QUESTION_COLUMN]
    required = key_columns + [VALUE_COLUMN]
    missing_columns = [column for column in required if column not in dataframe.columns]
    if missing_columns:
        return {
            "rule_id": "rule_002",
            "passed": False,
            "severity": "error",
            "detail": {"error": "Missing required columns", "missing_columns": missing_columns},
        }
    if dataframe.empty:
        return {
            "rule_id": "rule_002",
            "passed": False,
            "severity": "error",
            "detail": {"error": "Input data is empty"},
        }

    invalid_counts = {}
    for column in key_columns:
        values = dataframe[column]
        blank = values.astype(object).map(
            lambda value: isinstance(value, str) and not value.strip()
        ).astype(bool)
        count = int((values.isna() | blank).sum())
        if count:
            invalid_counts[column] = count
    if invalid_counts:
        return {
            "rule_id": "rule_002",
            "passed": False,
            "severity": "error",
            "detail": {"error": "Subject, day, or question contains empty values", "invalid_counts": invalid_counts},
        }

    working = dataframe.loc[:, required].reset_index(drop=True).copy()
    working[VALUE_COLUMN] = pd.to_numeric(working[VALUE_COLUMN], errors="coerce")
    anomalies = []
    errors = []
    for _, group in working.groupby([IDENTITY_COLUMN, DAY_COLUMN], sort=False, observed=True):
        issues = []
        valid = group[VALUE_COLUMN].map(
            lambda value: isinstance(value, Real) and math.isfinite(value)
        )
        if not valid.all():
            issues.append("6_Value contains non-numeric or non-finite values")
        questions = group[QUESTION_COLUMN].drop_duplicates().tolist()
        if len(questions) < 2:
            issues.append("Fewer than 2 distinct questions")

        identity_day = group[[IDENTITY_COLUMN, DAY_COLUMN]].iloc[:1].to_dict("records")[0]
        group_info = {
            "identity": identity_day[IDENTITY_COLUMN],
            "day": identity_day[DAY_COLUMN],
        }
        if issues:
            errors.append({**group_info, "issues": issues})
            continue

        standard_deviation = float(group[VALUE_COLUMN].std(ddof=1))
        if not math.isfinite(standard_deviation):
            errors.append({**group_info, "issues": ["Unable to calculate a finite standard deviation"]})
        elif standard_deviation < STD_THRESHOLD:
            anomalies.append(
                {
                    **group_info,
                    "questions": questions,
                    "standard_deviation": standard_deviation,
                    "issue_type": "flatliners",
                }
            )

    if anomalies or errors:
        detail = {"anomalies": anomalies, "errors": errors}
    else:
        detail = {"message": "Data quality, no flatliners issue"}
    return {
        "rule_id": "rule_002",
        "passed": not anomalies and not errors,
        "severity": "error",
        "detail": detail,
    }
