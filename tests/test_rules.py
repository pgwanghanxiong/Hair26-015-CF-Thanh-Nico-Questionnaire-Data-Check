from data_check.core import run_check
from data_check.rules.rule_001_missing import check_missing

import pandas as pd


def example_data(rows):
    return [
        {
            "1_Study": row["A"],
            "2_Respondent Serial Number": row["B"],
            "3_Day": row["C"],
            "5_Dqs": "Q1",
        }
        for row in rows
    ]


def test_missing_questions_are_checked_per_day():
    rows = [
        {"A": "study", "B": "001", "C": 1},
        {"A": "study", "B": "001", "C": 1},
        {"A": "study", "B": "002", "C": 1},
        {"A": "study", "B": "001", "C": 14},
        {"A": "study", "B": "002", "C": 14},
    ]
    data = example_data(rows)
    data[1]["5_Dqs"] = "Q2"
    data[3]["5_Dqs"] = "Q3"
    data[4]["5_Dqs"] = "Q3"
    data.append(data[1].copy())
    result = run_check(data, ["rule_001"])[1]
    assert result["rule_id"] == "rule_001_missing"
    assert result["passed"] is False
    assert result["severity"] == "error"
    assert result["detail"]["missing_records"] == [
        {"identity": "002", "day": 1, "question": "Q2"}
    ]


def test_complete_questions_pass_even_if_answer_is_null():
    data = example_data([{"A": "study", "B": "001", "C": 1}, {"A": "study", "B": "002", "C": 1}])
    data[0]["6_Value"] = None
    result = run_check(data, ["rule_001"])[1]
    assert result["passed"] is True
    assert result["severity"] == "error"
    assert result["detail"] == {"message": "Data quality, no missing value"}


def test_missing_required_column_returns_error():
    result = check_missing(pd.DataFrame({"2_Respondent Serial Number": ["001"], "3_Day": [1]}))
    assert result["passed"] is False
    assert result["detail"]["missing_columns"] == ["5_Dqs"]


def test_missing_record_keys_return_error():
    data = example_data([{"A": "study", "B": "001", "C": 1}, {"A": "study", "B": " ", "C": None}])
    data[1]["5_Dqs"] = ""
    result = run_check(data, ["rule_001"])[1]
    assert result["passed"] is False
    assert result["detail"]["invalid_counts"] == {
        "2_Respondent Serial Number": 1,
        "3_Day": 1,
        "5_Dqs": 1,
    }


def test_empty_input_returns_error():
    result = check_missing(pd.DataFrame(columns=["2_Respondent Serial Number", "3_Day", "5_Dqs"]))
    assert result["passed"] is False
    assert "error" in result["detail"]


def test_mean_negative_and_zero():
    result = run_check(
        example_data([{"A": -2, "B": 1, "C": 0}, {"A": 0, "B": 3, "C": 0}]),
        ["rule_002"],
    )[1]
    assert result["passed"] is False
    assert result["detail"]["means"] == {
        "1_Study": -1.0, "2_Respondent Serial Number": 2.0, "3_Day": 0.0
    }


def test_median_nonnegative():
    result = run_check(
        example_data([{"A": -4, "B": 0, "C": 1}, {"A": 4, "B": 2, "C": 3}]),
        ["rule_003"],
    )[1]
    assert result["passed"] is True
    assert result["detail"]["medians"] == {
        "1_Study": 0.0, "2_Respondent Serial Number": 1.0, "3_Day": 2.0
    }


def test_numeric_rules_do_not_pass_without_numeric_values():
    results = run_check(
        example_data([{"A": "x", "B": "y", "C": "z"}]), ["rule_002", "rule_003"]
    )
    assert all(result["passed"] is False for result in results[1:])
