"""规则 004：等待实现。"""

import pandas as pd

from data_check.rule_registry import RuleResult, register_rule


@register_rule("rule_004")
def check_rule_004(dataframe: pd.DataFrame) -> RuleResult:
    return {"rule_id": "rule_004", "passed": False, "severity": "info", "detail": {"status": "not_implemented"}}
