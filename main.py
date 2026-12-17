"""Run both interfaces with python -m uvicorn main:app."""

from fastapi import FastAPI

from data_analysis.api import router as analysis_router
from data_check.api import router as check_router

app = FastAPI(title="Questionnaire Data API")
app.include_router(check_router)
app.include_router(analysis_router)
