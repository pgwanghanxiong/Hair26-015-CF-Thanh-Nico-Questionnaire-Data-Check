"""数据校验入口，不依赖 Web 框架。"""

import logging
from typing import Any

import pandas as pd

from data_check import rules  # 导入规则模块，触发装饰器注册。
from data_check.rule_registry import RULES, RuleResult

logger = logging.getLogger(__name__)

# 标准样例中 Excel 的 A、B、C、E 列对应的表头。
REQUIRED_COLUMNS = ("1_Study", "2_Respondent Serial Number", "3_Day", "5_Dqs")


def validate_schema(dataframe: pd.DataFrame) -> RuleResult:
    """对照 data_example 文件夹中的标准样例校验输入格式。"""
    missing = [column for column in REQUIRED_COLUMNS if column not in dataframe.columns]
    empty = []
    for column in REQUIRED_COLUMNS:
        if column in dataframe.columns:
            values = dataframe[column]
            blank = values.astype(object).map(
                lambda value: isinstance(value, str) and not value.strip()
            ).astype(bool)
            if (values.isna() | blank).all():
                empty.append(column)

    errors = []
    if missing:
        errors.append(f"缺少必需列: {', '.join(missing)}")
    if empty:
        errors.append(f"必需列全空: {', '.join(empty)}")
    return {
        "rule_id": "schema_check",
        "passed": not errors,
        "severity": "error" if errors else "info",
        "detail": {
            "missing_columns": missing,
            "empty_columns": empty,
            "message": "；".join(errors) if errors else "输入格式校验通过",
        },
    }


def run_check(
    data: list[dict[str, Any]], rule_list: list[str] | None = None
) -> list[RuleResult]:
    if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
        raise ValueError("data 必须是字典组成的列表")
    if rule_list is not None and (
        not isinstance(rule_list, list)
        or not all(isinstance(rule_id, str) for rule_id in rule_list)
    ):
        raise ValueError("rule_list 必须是规则 ID 字符串列表")

    dataframe = pd.DataFrame(data)
    schema_result = validate_schema(dataframe)
    if not schema_result["passed"]:
        return [schema_result]
    selected = list(RULES) if rule_list is None else rule_list
    unknown = [rule_id for rule_id in selected if rule_id not in RULES]
    if unknown:
        raise ValueError(f"未知规则: {', '.join(unknown)}")

    results: list[RuleResult] = [schema_result]
    for rule_id in selected:
        try:
            results.append(RULES[rule_id](dataframe.copy(deep=True)))
        except Exception:
            logger.exception("规则执行失败: %s", rule_id)
            results.append(
                {
                    "rule_id": rule_id,
                    "passed": False,
                    "severity": "error",
                    "detail": {"error": "规则执行失败，详情请查看服务日志"},
                }
            )
    return results


if __name__ == "__main__":
    from pprint import pprint

    example = [
        {"1_Study": "Study 1", "2_Respondent Serial Number": "001", "3_Day": None, "5_Dqs": "Q1"},
        {"1_Study": "Study 1", "2_Respondent Serial Number": "002", "3_Day": 4, "5_Dqs": "Q1"},
    ]
    pprint(run_check(example, ["rule_001"]))
    pprint(run_check(example, ["rule_002", "rule_003"]))
    pprint(run_check(example))
