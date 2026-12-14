"""规则 006：等待实现。"""

import pandas as pd

from data_check.rule_registry import RuleResult, register_rule


@register_rule("rule_006")
def check_rule_006(dataframe: pd.DataFrame) -> RuleResult:
    return {"rule_id": "rule_006", "passed": False, "severity": "info", "detail": {"status": "not_implemented"}}
