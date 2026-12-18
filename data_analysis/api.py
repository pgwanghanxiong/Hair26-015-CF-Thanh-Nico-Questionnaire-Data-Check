"""HTTP interface for questionnaire analysis."""

import logging
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Response, UploadFile

from .analysis import analyze_csv

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Analysis"])
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
MAX_CSV_BYTES = 5 * 1024 * 1024


@router.post(
    "/analysis",
    summary="上传问卷 CSV 并下载统计结果",
    response_class=Response,
    responses={
        200: {
            "description": "Excel 工作簿，含描述统计和产品两两显著性检验。",
            "content": {XLSX_MEDIA_TYPE: {"schema": {"type": "string", "format": "binary"}}},
            "headers": {"X-Experiment-Type": {"schema": {
                "type": "string", "enum": ["independent", "paired", "mixed"],
            }}},
        },
        400: {"description": "CSV 编码、结构或数据不符合要求。"},
        413: {"description": "CSV 文件超过 5 MiB。"},
    },
)
def analyze_questionnaire(
    file: Annotated[UploadFile, File(description="UTF-8 CSV（可带 BOM），最大 5 MiB。")],
) -> Response:
    """在 Swagger 点击 **Try it out**，选择 CSV 文件并执行。

    - **宽表**：首两列是 `2_Respondent Serial Number`、`4_Leg`，其余列为
      `Day{数字}_{题名}`，例如 `Day1_Q1`。
    - **长表**：使用 `1_Study,2_Respondent Serial Number,3_Day,4_Leg,5_Dqs,6_Value`，
      每份文件仅含一个 Study；`3_Day` 为非负整数（最多 9 位），重复评分取均值。
    - 至少两个产品；受试者 ID 保留前导零，评分为有限数字或留空。
      最多处理 10,000 个产品对与题目的组合；长表转宽后最多 100 万个评分格。
    - 按单个受试者测评的最大产品数自动分流：1 用 Welch t 检验，
      2 用配对 t 检验，3 及以上逐对优先用配对 t 检验，配对不足时回退到独立 Student t 检验。
      无法计算的 p 值留空；响应头 `X-Experiment-Type` 标注所选设计。
    - 下载的 Excel 含 `descriptive_statistics`（各题各产品均值）和
      `significance_tests`（`dq`、`T1`、`T2`、`P_value`）。
    """
    logger.info("[ANALYSIS] API called")
    if file.size is not None and file.size > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="CSV must not exceed 5 MiB.")
    try:
        experiment_type, workbook = analyze_csv(file.file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return Response(
        content=workbook,
        media_type=XLSX_MEDIA_TYPE,
        headers={
            "Content-Disposition": 'attachment; filename="questionnaire_analysis.xlsx"',
            "X-Experiment-Type": experiment_type.value,
        },
    )
