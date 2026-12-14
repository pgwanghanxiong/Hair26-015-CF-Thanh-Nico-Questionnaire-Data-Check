"""示例：检查数值列的中位数是否均大于或等于零。"""

import math

import pandas as pd

from data_check.rule_registry import RuleResult, register_rule


@register_rule("rule_003")
def check_median(dataframe: pd.DataFrame) -> RuleResult:
    numeric = dataframe.select_dtypes(include="number")
    medians = numeric.median()
    values = {
        str(column): float(value) if math.isfinite(float(value)) else None
        for column, value in medians.items()
    }
    passed = bool(values) and all(value is not None and value >= 0 for value in values.values())
    return {
        "rule_id": "rule_003",
        "passed": passed,
        "severity": "info" if passed else "warning",
        "detail": {"medians": values, "threshold": 0},
    }
