import pandas as pd

from data_check.core import run_check, validate_schema
from data_check.rule_registry import RULES


def test_schema_reports_missing_and_blank_columns():
    dataframe = pd.DataFrame({
        "1_Study": [None, "  "],
        "2_Respondent Serial Number": ["", None],
        "3_Day": [1, 2],
    })
    result = validate_schema(dataframe)
    assert result["passed"] is False
    assert result["severity"] == "error"
    assert result["detail"]["missing_columns"] == ["5_Dqs"]
    assert result["detail"]["empty_columns"] == ["1_Study", "2_Respondent Serial Number"]
    assert "5_Dqs" in result["detail"]["message"]
    assert "1_Study" in result["detail"]["message"]


def test_schema_accepts_zero_false_and_partially_empty_columns():
    dataframe = pd.DataFrame({
        "1_Study": ["", "study"],
        "2_Respondent Serial Number": [None, "id"],
        "3_Day": [0, None],
        "5_Dqs": [False, None],
    })
    result = validate_schema(dataframe)
    assert result["passed"] is True
    assert result["detail"]["empty_columns"] == []


def test_schema_reports_empty_categorical_columns():
    columns = ["1_Study", "2_Respondent Serial Number", "3_Day", "5_Dqs"]
    dataframe = pd.DataFrame({column: pd.Series(dtype="category") for column in columns})
    result = validate_schema(dataframe)
    assert result["passed"] is False
    assert result["detail"]["empty_columns"] == columns


def test_failed_schema_stops_rules(monkeypatch):
    def should_not_run(dataframe):
        raise AssertionError("Rule must not run when schema validation fails")

    monkeypatch.setitem(RULES, "rule_001", should_not_run)
    results = run_check([{"1_Study": "study", "3_Day": 1}], ["rule_001"])
    assert len(results) == 1
    assert results[0]["rule_id"] == "schema_check"
    assert results[0]["passed"] is False
    assert results[0]["detail"]["missing_columns"] == [
        "2_Respondent Serial Number", "5_Dqs"
    ]


def test_successful_schema_precedes_selected_rules():
    data = [{
        "1_Study": "study",
        "2_Respondent Serial Number": "id",
        "3_Day": 0,
        "5_Dqs": "Q1",
    }]
    assert [r["rule_id"] for r in run_check(data, ["rule_001"])] == [
        "schema_check", "rule_001_missing"
    ]
    assert [r["rule_id"] for r in run_check(data, [])] == ["schema_check"]
