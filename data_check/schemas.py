"""API 请求和规则结果的数据模型。"""

from typing import Any, Literal

from pydantic import BaseModel


class CheckRequest(BaseModel):
    data: list[dict[str, Any]]
    rule_list: list[str] | None = None


class RuleResult(BaseModel):
    rule_id: str
    passed: bool
    severity: Literal["warning", "error", "info"]
    detail: dict[str, Any]
