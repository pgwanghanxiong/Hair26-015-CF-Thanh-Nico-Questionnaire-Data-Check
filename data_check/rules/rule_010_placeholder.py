"""规则 010：等待实现。"""

import pandas as pd

from data_check.rule_registry import RuleResult, register_rule


@register_rule("rule_010")
def check_rule_010(dataframe: pd.DataFrame) -> RuleResult:
    return {"rule_id": "rule_010", "passed": False, "severity": "info", "detail": {"status": "not_implemented"}}
