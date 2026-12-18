"""Run both interfaces with python main.py."""

from fastapi import FastAPI
import uvicorn

from data_analysis.api import router as analysis_router
from data_check.api import router as check_router

app = FastAPI(title="Questionnaire Data API")
app.include_router(check_router)
app.include_router(analysis_router)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
