"""FastAPI 接口。"""

from io import BytesIO
from typing import Annotated

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request

from data_check.core import run_check
from data_check.rule_registry import RuleResult as RuleResultData
from data_check.schemas import CheckRequest, RuleResult

app = FastAPI(title="Data Check API")


@app.post("/check", response_model=list[RuleResult])
def check_json(request: CheckRequest) -> list[RuleResultData]:
    try:
        return run_check(request.data, request.rule_list)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/check/csv", response_model=list[RuleResult])
async def check_csv(
    request: Request,
    rule_list: Annotated[list[str] | None, Query()] = None,
) -> list[RuleResultData]:
    content = await request.body()
    try:
        dataframe = pd.read_csv(BytesIO(content), encoding="utf-8-sig")
    except (UnicodeDecodeError, pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
        raise HTTPException(status_code=400, detail="CSV 为空或格式不正确，请使用 UTF-8 编码") from exc
    try:
        return run_check(dataframe.to_dict(orient="records"), rule_list)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
