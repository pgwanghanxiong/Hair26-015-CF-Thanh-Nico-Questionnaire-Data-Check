"""规则 009：等待实现。"""

import pandas as pd

from data_check.rule_registry import RuleResult, register_rule


@register_rule("rule_009")
def check_rule_009(dataframe: pd.DataFrame) -> RuleResult:
    return {"rule_id": "rule_009", "passed": False, "severity": "info", "detail": {"status": "not_implemented"}}
