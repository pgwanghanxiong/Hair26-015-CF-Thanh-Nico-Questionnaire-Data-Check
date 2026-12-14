# Rule 001：问卷完整性校验，按时间点检查每个受试者是否集齐该时间点全部问卷问题。
# 校验同一 day 下的问题记录是否齐全，并检查已有记录的答案是否为空。

import pandas as pd

from data_check.rule_registry import RuleResult, register_rule

IDENTITY_COLUMN = "2_Respondent Serial Number"
DAY_COLUMN = "3_Day"
QUESTION_COLUMN = "5_Dqs"
VALUE_COLUMN = "6_Value"


@register_rule("rule_001")
def check_missing(dataframe: pd.DataFrame) -> RuleResult:
    key_columns = [IDENTITY_COLUMN, DAY_COLUMN, QUESTION_COLUMN]
    required = key_columns + [VALUE_COLUMN]
    missing_columns = [column for column in required if column not in dataframe.columns]
    if missing_columns:
        return {
            "rule_id": "rule_001_missing",
            "passed": False,
            "severity": "error",
            "detail": {"error": "缺少必需列", "missing_columns": missing_columns},
        }

    if dataframe.empty:
        return {
            "rule_id": "rule_001_missing",
            "passed": False,
            "severity": "error",
            "detail": {"error": "输入数据为空"},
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
            "rule_id": "rule_001_missing",
            "passed": False,
            "severity": "error",
            "detail": {"error": "受试者、时间点或问题存在空值", "invalid_counts": invalid_counts},
        }

    missing_records = []
    for day, day_data in dataframe.groupby(DAY_COLUMN, sort=False, observed=True):
        questions = day_data[QUESTION_COLUMN].drop_duplicates().tolist()
        for identity, identity_data in day_data.groupby(IDENTITY_COLUMN, sort=False, observed=True):
            answered = set(identity_data[QUESTION_COLUMN])
            for question in questions:
                if question not in answered:
                    missing_records.append(
                        {"identity": identity, "day": day, "question": question}
                    )

    values = dataframe[VALUE_COLUMN]
    blank = values.astype(object).map(
        lambda value: isinstance(value, str) and not value.strip()
    ).astype(bool)
    empty_answers = dataframe.loc[values.isna() | blank, key_columns].drop_duplicates()
    for row in empty_answers.to_dict(orient="records"):
        missing_records.append(
            {
                "identity": row[IDENTITY_COLUMN],
                "day": row[DAY_COLUMN],
                "question": row[QUESTION_COLUMN],
            }
        )

    detail = (
        {"missing_records": pd.DataFrame(missing_records).to_dict(orient="records")}
        if missing_records
        else {"message": "Data quality, no missing value"}
    )
    return {
        "rule_id": "rule_001_missing",
        "passed": not missing_records,
        "severity": "error",
        "detail": detail,
    }
