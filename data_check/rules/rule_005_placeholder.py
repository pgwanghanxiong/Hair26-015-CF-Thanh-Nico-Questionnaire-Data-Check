"""规则 005：等待实现。"""

import pandas as pd

from data_check.rule_registry import RuleResult, register_rule


@register_rule("rule_005")
def check_rule_005(dataframe: pd.DataFrame) -> RuleResult:
    return {"rule_id": "rule_005", "passed": False, "severity": "info", "detail": {"status": "not_implemented"}}
