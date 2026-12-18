"""FastAPI 接口。"""

import logging
from io import BytesIO
from typing import Annotated

import pandas as pd
from fastapi import APIRouter, HTTPException, Query, Request

from data_check.core import run_check
from data_check.rule_registry import RuleResult as RuleResultData
from data_check.schemas import CheckRequest, RuleResult

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Check"])


@router.post("/check", response_model=list[RuleResult], summary="校验 JSON 问卷记录")
def check_json(request: CheckRequest) -> list[RuleResultData]:
    """每项 `data` 是一行记录。省略 `rule_list` 执行全部规则；传空列表仅校验结构。

    返回结构及规则结果；HTTP 200 不代表所有规则通过，请检查各项 `passed`。
    """
    logger.info("[CHECK-JSON] API called")
    try:
        return run_check(request.data, request.rule_list)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "/check/csv",
    response_model=list[RuleResult],
    summary="校验 CSV 问卷记录",
    openapi_extra={"requestBody": {"required": True, "content": {"text/csv": {
        "schema": {"type": "string"},
        "example": "1_Study,2_Respondent Serial Number,3_Day,4_Leg,5_Dqs,6_Value\nDemo,001,1,A,Q1,5",
    }}}},
)
async def check_csv(
    request: Request,
    rule_list: Annotated[list[str] | None, Query()] = None,
) -> list[RuleResultData]:
    """提交原始 UTF-8 CSV 文本（不是文件表单）。省略 `rule_list` 执行全部规则。

    返回结构及规则结果；HTTP 200 不代表所有规则通过，请检查各项 `passed`。
    """
    logger.info("[CHECK-CSV] API called")
    content = await request.body()
    try:
        dataframe = pd.read_csv(BytesIO(content), encoding="utf-8-sig")
    except (UnicodeDecodeError, pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
        raise HTTPException(status_code=400, detail="CSV 为空或格式不正确，请使用 UTF-8 编码") from exc
    try:
        return run_check(dataframe.to_dict(orient="records"), rule_list)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
