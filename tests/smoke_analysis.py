"""Run against the local API: python tests\\smoke_analysis.py."""

import json
import sys
from contextlib import closing
from io import BytesIO
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from openpyxl import load_workbook

BASE = "http://127.0.0.1:8000"
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
HEADER = "2_Respondent Serial Number,4_Leg,Day1_Q1\n"
LONG_HEADER = "1_Study,2_Respondent Serial Number,3_Day,4_Leg,5_Dqs,6_Value\n"
urlopen = build_opener(ProxyHandler({})).open


def post(path: str, data: bytes, media_type: str):
    return urlopen(Request(BASE + path, data, {"Content-Type": media_type}), timeout=20)


def upload(text: str | bytes):
    content = text.encode() if isinstance(text, str) else text
    body = (
        b'--file\r\nContent-Disposition: form-data; name="file"; filename="sample.csv"\r\n'
        b"Content-Type: text/csv\r\n\r\n" + content + b"\r\n--file--\r\n"
    )
    return post("/analysis", body, "multipart/form-data; boundary=file")


def main() -> None:
    with urlopen(BASE + "/docs", timeout=5) as page:
        assert "SwaggerUIBundle" in page.read().decode()
    with urlopen(BASE + "/openapi.json", timeout=5) as schema:
        paths = json.load(schema)["paths"]
    assert "text/csv" in paths["/check/csv"]["post"]["requestBody"]["content"]
    analysis = paths["/analysis"]["post"]
    assert "multipart/form-data" in analysis["requestBody"]["content"]
    assert analysis["responses"]["200"]["content"][XLSX_MEDIA_TYPE]["schema"]["format"] == "binary"

    sample = b"Demo,001,1,A,Q1,5\n"
    with post("/check/csv?rule_list=rule_001", LONG_HEADER.encode() + sample, "text/csv") as result:
        assert json.load(result)[0]["passed"]
    record = dict(zip(LONG_HEADER.strip().split(","), ["Demo", "001", 1, "A", "Q1", 5]))
    with post("/check", json.dumps({"data": [record], "rule_list": []}).encode(), "application/json") as result:
        assert [row["rule_id"] for row in json.load(result)] == ["schema_check"]

    for design, csv, means, comparisons in (
        ("independent", HEADER + "001,=A1,2\n002,=A1,4\n003,B,5\n004,B,7\n", (3, 6), 1),
        ("paired", "\ufeff" + LONG_HEADER + "Demo,001,1,A,Q1,2\nDemo,001,1,B,Q1,5\n"
         "Demo,002,1,A,Q1,4\nDemo,002,1,B,Q1,6\n", (3, 5.5), 1),
        ("mixed", HEADER + "001,A,2\n001,B,3\n001,C,6\n002,A,4\n002,B,7\n002,C,8\n",
         (3, 5, 7), 3),
    ):
        with upload(csv) as result:
            assert result.headers["X-Experiment-Type"] == design
            assert result.headers.get_content_type() == XLSX_MEDIA_TYPE
            assert "attachment" in result.headers["Content-Disposition"]
            workbook = load_workbook(BytesIO(result.read()), read_only=True)
        with closing(workbook):
            assert workbook.sheetnames == ["descriptive_statistics", "significance_tests"]
            summary = workbook["descriptive_statistics"]
            assert list(summary.values)[1] == ("Day1_Q1", *means)
            if design == "independent":
                assert summary["B1"].value == "=A1" and summary["B1"].data_type == "s"
            headings, *rows = workbook["significance_tests"].values
            assert headings == ("dq", "T1", "T2", "P_value")
            assert len(rows) == comparisons and all(0 <= row[3] <= 1 for row in rows)

    with upload(HEADER + "001,A,2\n002,B,\n") as result:
        with closing(load_workbook(BytesIO(result.read()), read_only=True)) as workbook:
            assert workbook["significance_tests"]["D2"].value is None

    for data, status in (
        (HEADER, 400),
        (HEADER + "001,A,1,unexpected\n", 400),
        (HEADER + "001,A,1\n001,B,inf\n", 400),
        (LONG_HEADER + "First,001,1,A,Q1,1\nSecond,001,1,B,Q1,2\n", 400),
        (b"x" * (5 * 1024 * 1024 + 1), 413),
    ):
        try:
            with upload(data):
                raise AssertionError(f"Expected HTTP {status}")
        except HTTPError as exc:
            with exc:
                assert exc.code == status and json.load(exc)["detail"]


if __name__ == "__main__":
    if len(sys.argv) > 1:
        BASE = f"http://127.0.0.1:{int(sys.argv[1])}"
    main()
    print("Swagger, check endpoints and analysis downloads passed.")
