# Questionnaire Data API

A pandas-based questionnaire validation and analysis tool with a local Python
interface and a FastAPI app. Business rules, orchestration, and HTTP endpoints are
separated. Rules are registered using decorators.

For the Chinese documentation, see [README.md](README.md).

## 1. Project Structure and File Responsibilities

```text
Project root/
|-- README.md
|-- README.en.md
|-- requirements.txt               # Direct runtime dependencies
|-- main.py                        # Registers Check and Analysis routes
|-- data_analysis/
|   |-- api.py                     # Analysis route
|   |-- analysis.py                # Method selection, statistics and Excel export
|   |-- input_schema.py            # CSV parsing, validation and long-format conversion
|   `-- algorithms/               # Independent, paired and mixed designs
|-- tests/
|   |-- smoke_analysis.py          # HTTP smoke test
|   |-- test_rules.py              # Includes some outdated rule assertions
|   `-- test_schema.py             # Input schema validation tests
|-- data_check/
|   |-- __init__.py                # Python package initializer
|   |-- schemas.py                 # Pydantic request and response models
|   |-- rule_registry.py           # Registration decorator, registry, result type
|   |-- core.py                    # Input validation and rule execution
|   |-- api.py                     # Check routes for JSON and CSV
|   `-- rules/
|   |   |-- __init__.py            # Imports rule modules to register them
|   |   |-- rule_001_missing.py    # Missing question records and empty answers
|   |   |-- rule_002_mean.py       # Flatliners standard deviation check
|   |   |-- rule_003_median.py     # Example median check
|   |   |-- rule_004_placeholder.py
|   |   |-- rule_005_placeholder.py
|   |   |-- rule_006_placeholder.py
|   |   |-- rule_007_placeholder.py
|   |   |-- rule_008_placeholder.py
|   |   |-- rule_009_placeholder.py
|   |   `-- rule_010_placeholder.py
`-- data_example/
    |-- analysis_sample.csv               # Ready to upload to /analysis
    |-- data_example_imput.xlsx           # Reference input template
    `-- rule_001_simulated_input.xlsx     # Simulated missing-data example
```

`.venv` is a local virtual environment. `__pycache__` and `.pytest_cache` contain
generated caches, not source backups. Offline installation packages are no
longer included.

### Execution Flow

1. Importing [core.py](data_check/core.py) imports the `rules` package.
2. [rules/__init__.py](data_check/rules/__init__.py) imports each rule module,
   triggering decorators such as `@register_rule("rule_001")`.
3. [rule_registry.py](data_check/rule_registry.py) stores rule IDs and functions
   in `RULES`.
4. A local caller or HTTP endpoint passes a list of records to `run_check`.
5. `run_check` builds a DataFrame and calls `validate_schema`. If validation
   passes, selected rules run in the requested order, each with a separate data
   copy. A rule execution exception is logged and converted into a failed
   result; subsequent rules continue.
6. Results are returned as a list, beginning with `schema_check`. The API
   validates responses using [schemas.py](data_check/schemas.py) and returns JSON.

## 2. Installation and Running

Verified environment: Windows 64-bit, Python 3.13. Run commands from the project
root. The requirements files list direct dependencies; pip installs their
transitive dependencies automatically. Installation below requires network access.

### Create an Environment and Install Dependencies

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Skip environment creation if `.venv` already exists. Commands use the environment's
Python explicitly, so activation is optional:

```powershell
.\.venv\Scripts\Activate.ps1
```

For development and testing:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest tests -q
```

Analysis accepts CSV uploads and returns Excel downloads. It does not accept Excel input.

### Start the API

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Add `--reload` for development. Open:

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI schema: `http://127.0.0.1:8000/openapi.json`

Press `Ctrl+C` to stop the server.

### Call the Core Directly

No web server is required:

```python
from data_check.core import run_check

data = [
    {"1_Study": "Demo", "2_Respondent Serial Number": "001",
     "3_Day": 1, "4_Leg": "L", "5_Dqs": "Q1", "6_Value": 1},
    {"1_Study": "Demo", "2_Respondent Serial Number": "001",
     "3_Day": 1, "4_Leg": "L", "5_Dqs": "Q2", "6_Value": 2},
]
results = run_check(data, ["rule_001", "rule_002"])
print(results)
```

## 3. Input Format and Rule Selection

| Excel position | Actual column name | Meaning |
|---|---|---|
| A | `1_Study` | Study |
| B | `2_Respondent Serial Number` | Subject ID |
| C | `3_Day` | Time point |
| D | `4_Leg` | Leg |
| E | `5_Dqs` | Question name |
| F | `6_Value` | Answer |

Schema validation requires the actual column names corresponding to A, B, C,
and E. Each required column must contain at least one value that is neither
missing nor a blank or whitespace-only string. Zero and `False` are valid.
Configure required columns through `REQUIRED_COLUMNS` in `core.py`; the reference
Excel file is not read at runtime. Rules 001 and 002 additionally require `6_Value`.

- Omit `rule_list`, or use JSON `null` / Python `None`: run all 10 registered rules.
- Use `[]`: return only the schema validation result.
- Use `["rule_001", "rule_002"]`: run only those rules.
- Rule 001 is selected using `rule_001`, but its output ID is `rule_001_missing`.

### Rules

- **rule_001:** Derives the expected questions from each day's input, checks
  subject-level question coverage, and reports empty answers in
  `detail.missing_records`. If duplicate question records contain any empty
  answer, that subject/day/question is reported.
- **rule_002:** Groups by subject and day and calculates the sample standard
  deviation (`ddof=1`) across question answers. A result below
  `STD_THRESHOLD=5`, configured near the top of the rule file, is flagged as
  `flatliners`. At least two distinct questions are required. Every numeric
  record participates, including duplicate question records. Findings appear
  in `detail.anomalies`; group-level data errors appear in `detail.errors`.
- **rule_003:** Example rule checking whether numeric column medians are all
  greater than or equal to zero.
- **rule_004 through rule_010:** Placeholders returning `not_implemented`;
  they do not perform business validation yet.

Rules 001 and 002 do not additionally group by study or leg. Rule 001 cannot
detect a question missing from every subject on a given day because its expected
question list comes from the current input, not an external questionnaire.

## 4. API Usage

### POST /check: JSON

Start the server, then run this example in another PowerShell terminal:

```powershell
$body = @{
    rule_list = @("rule_001", "rule_002")
    data = @(
        @{
            "1_Study" = "Demo"
            "2_Respondent Serial Number" = "001"
            "3_Day" = 1
            "4_Leg" = "L"
            "5_Dqs" = "Q1"
            "6_Value" = 1
        },
        @{
            "1_Study" = "Demo"
            "2_Respondent Serial Number" = "001"
            "3_Day" = 1
            "4_Leg" = "L"
            "5_Dqs" = "Q2"
            "6_Value" = 2
        }
    )
} | ConvertTo-Json -Depth 6

Invoke-RestMethod -Uri "http://127.0.0.1:8000/check" -Method Post `
    -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 10
```

Schema validation and rule 001 pass. Rule 002 reports a flatliners finding with
a sample standard deviation of approximately 0.707.

### POST /check/csv: Raw CSV Content

Use UTF-8 or UTF-8 with BOM, with actual column names in the header:

```csv
1_Study,2_Respondent Serial Number,3_Day,4_Leg,5_Dqs,6_Value
Demo,001,1,L,Q1,1
Demo,001,1,L,Q2,2
```

Save this as `sample.csv` and run:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/check/csv?rule_list=rule_001&rule_list=rule_002" -H "Content-Type: text/csv" --data-binary "@sample.csv"
```

The endpoint accepts raw file content, not `multipart/form-data`; do not use
`-F`. Repeat the query parameter to select multiple rules. Omitting it runs all
registered rules.

pandas infers CSV column types, so numeric-looking IDs may lose leading zeros.
Prefer JSON with string IDs when preserving their exact representation matters.

### Responses and Errors

The response is a list of objects containing `rule_id`, `passed`, `severity`,
and `detail`. `detail` is always a dictionary. Rules 001 and 002 use a fixed
severity of `error`, including successful results; inspect `passed` to determine
whether validation succeeded.

| Condition | Behavior |
|---|---|
| Required column missing or entirely empty | HTTP 200 with only a failed `schema_check`; no rules run |
| Rule finding or insufficient data | HTTP 200 with `passed=false` for the relevant rule |
| Unknown rule after schema validation passes | HTTP 400 |
| Invalid JSON request model | HTTP 422 |
| Empty CSV, decoding failure, or CSV parsing error | HTTP 400 |
| Exception inside a rule | Failed rule result; full exception is logged |

Results are returned to the caller and are not automatically saved to a file.
Some existing schema and error messages remain in Chinese; this English document
does not change application localization.

### POST /analysis: CSV upload and Excel download

Open `/docs` → **Analysis** → **Try it out**. Upload [analysis_sample.csv](data_example/analysis_sample.csv), click **Execute**, and download `questionnaire_analysis.xlsx`.

```powershell
curl.exe -f -F "file=@data_example\analysis_sample.csv;type=text/csv" "http://127.0.0.1:8000/analysis" -o questionnaire_analysis.xlsx
```

Upload a UTF-8 CSV (optional BOM). Use wide format with `2_Respondent Serial Number` and `4_Leg` first, followed by `Day{number}_{question}` metrics, or the six-column long format in section 3 with one study per file. At least two products are required; leading zeros in IDs are preserved. The workbook contains `descriptive_statistics` and `significance_tests`; the `X-Experiment-Type` response header identifies the selected design. Invalid input returns 400; files over 5 MiB return 413.

The endpoint does not generate business reports or database exports. With the server running, use `.\.venv\Scripts\python.exe tests\smoke_analysis.py` to check the endpoints.

## 5. Source Recovery and Test Status

The 18 original `.py` files were recovered from local Git commit `84c64d8`,
without decompilation, branch rollback, or changes to commit history.

The post-recovery test run produced **8 passed and 5 failed**. The five failures
use outdated expectations: four have not been adapted to rule 001's empty-answer
validation, and one still tests rule 002's former mean-checking behavior.
They were restored unchanged and have not yet been updated. The current suite
must not be described as fully passing.

Keep `.py` source files in version control rather than only `.pyc` caches.
Confirm access permissions and data publication approval before uploading the
project or reference datasets.
