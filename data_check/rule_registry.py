"""规则注册中心；新增规则时使用 register_rule 装饰器。"""

from collections.abc import Callable
from typing import Any, Literal, TypedDict

import pandas as pd


class RuleResult(TypedDict):
    rule_id: str
    passed: bool
    severity: Literal["warning", "error", "info"]
    detail: dict[str, Any]


Rule = Callable[[pd.DataFrame], RuleResult]
RULES: dict[str, Rule] = {}


def register_rule(rule_id: str) -> Callable[[Rule], Rule]:
    def decorator(func: Rule) -> Rule:
        if rule_id in RULES:
            raise ValueError(f"规则已注册: {rule_id}")
        RULES[rule_id] = func
        return func

    return decorator
