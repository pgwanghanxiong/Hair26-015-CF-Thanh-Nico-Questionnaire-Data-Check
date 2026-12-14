"""规则 008：等待实现。"""

import pandas as pd

from data_check.rule_registry import RuleResult, register_rule


@register_rule("rule_008")
def check_rule_008(dataframe: pd.DataFrame) -> RuleResult:
    return {"rule_id": "rule_008", "passed": False, "severity": "info", "detail": {"status": "not_implemented"}}
