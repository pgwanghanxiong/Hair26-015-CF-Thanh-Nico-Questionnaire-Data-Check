"""API 请求和规则结果的数据模型。"""

from typing import Any, Literal

from pydantic import BaseModel, Field


class CheckRequest(BaseModel):
    data: list[dict[str, Any]] = Field(examples=[[{
        "1_Study": "Demo", "2_Respondent Serial Number": "001", "3_Day": 1,
        "4_Leg": "A", "5_Dqs": "Q1", "6_Value": 5,
    }]])
    rule_list: list[str] | None = None


class RuleResult(BaseModel):
    rule_id: str
    passed: bool
    severity: Literal["warning", "error", "info"]
    detail: dict[str, Any]
