# Questionnaire Data API

使用 pandas 实现的问卷数据校验和统计分析工具，通过同一个 FastAPI 应用提供接口。
业务规则、执行入口和 Web 接口相互分离，通过装饰器注册规则。

## 1. 目录结构与文件职责

```text
项目根目录/
├── README.md
├── requirements.txt              # API 和规则执行所需的直接依赖
├── main.py                       # 注册 Check 和 Analysis 路由
├── data_analysis/
│   ├── api.py                    # Analysis 路由
│   ├── analysis.py               # 方法分流、统计和 Excel 导出
│   ├── input_schema.py           # CSV 解析、校验和长表转换
│   └── algorithms/              # 独立、配对和混合设计
├── tests/
│   ├── smoke_analysis.py         # HTTP 冒烟测试
│   ├── test_rules.py             # 规则测试，部分仍使用旧规则断言
│   └── test_schema.py            # 输入结构校验测试
├── data_check/
│   ├── __init__.py               # Python 包入口
│   ├── schemas.py                # Pydantic 请求、响应模型
│   ├── rule_registry.py          # 注册装饰器、规则映射和结果类型
│   ├── core.py                   # 输入结构校验和规则执行入口
│   ├── api.py                    # Check 的 JSON、CSV 路由
│   └── rules/
│   │   ├── __init__.py           # 导入规则模块，触发注册
│   │   ├── rule_001_missing.py   # 问题记录和答案缺失检查
│   │   ├── rule_002_mean.py      # flatliners 标准差检查
│   │   ├── rule_003_median.py    # 中位数示例检查
│   │   ├── rule_004_placeholder.py
│   │   ├── rule_005_placeholder.py
│   │   ├── rule_006_placeholder.py
│   │   ├── rule_007_placeholder.py
│   │   ├── rule_008_placeholder.py
│   │   ├── rule_009_placeholder.py
│   │   └── rule_010_placeholder.py
└── data_example/
    ├── analysis_sample.csv               # 可直接上传到 /analysis
    ├── data_example_imput.xlsx           # 输入模板参考
    └── rule_001_simulated_input.xlsx     # 人工构造的缺失数据
```

`.venv` 是本机虚拟环境；`__pycache__` 和 `.pytest_cache` 是运行缓存，
都不是源码，也不应作为源码备份。当前不再保存 `offline_packages`。

### 调用关系

1. 导入 [core.py](data_check/core.py) 时，导入 `rules` 包。
2. [rules/__init__.py](data_check/rules/__init__.py) 导入各规则模块，
   执行 `@register_rule("rule_001")` 等装饰器。
3. [rule_registry.py](data_check/rule_registry.py) 将规则 ID 和函数写入 `RULES`。
4. 本地调用或 API 将记录列表交给 `run_check`。
5. `run_check` 转换 DataFrame，执行 `validate_schema`，通过后按选择顺序运行规则。
   每条规则接收独立的数据副本；单条规则异常会记录日志并包装为失败结果，
   后续规则继续执行。
6. 返回结果列表：首项是 `schema_check`，其后是各规则结果。
   API 使用 [schemas.py](data_check/schemas.py) 的模型校验响应并返回 JSON。

## 2. 安装与运行

已验证环境：Windows 64 位、Python 3.13。以下命令均从项目根目录执行。
依赖清单仅列直接依赖，pip 会自动安装它们的间接依赖；下面的安装需要联网。

### 创建环境并安装

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

已有 `.venv` 时无需重新创建。运行命令直接指定环境中的 Python，
不需要先激活环境。如需激活，可执行：

```powershell
.\.venv\Scripts\Activate.ps1
```

开发和测试环境使用：

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest tests -q
```

分析接口上传 CSV，下载 Excel；不接收 Excel 作为输入。

### 启动 API

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

开发时可加 `--reload`。访问：

- Swagger 文档：`http://127.0.0.1:8000/docs`
- OpenAPI 定义：`http://127.0.0.1:8000/openapi.json`

按 `Ctrl+C` 停止服务。

### 本地直接调用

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

## 3. 输入格式与规则选择

| Excel 位置 | 实际列名 | 含义 |
|---|---|---|
| A | `1_Study` | Study |
| B | `2_Respondent Serial Number` | 受试者 ID |
| C | `3_Day` | 时间点 |
| D | `4_Leg` | Leg |
| E | `5_Dqs` | 问题名称 |
| F | `6_Value` | 答案 |

结构校验要求 A、B、C、E 对应的实际列存在，且每列不能全部为缺失值、
空字符串或纯空白；0 和 False 不视为空。实际列清单配置在
`core.py` 的 `REQUIRED_COLUMNS` 中，运行时不读取参考 Excel。
rule_001 和 rule_002 另外要求 `6_Value` 存在。

- 省略 `rule_list` 或传 `null`：执行全部 10 条规则。
- 传 `[]`：仅返回结构校验结果。
- 传 `["rule_001", "rule_002"]`：仅执行所选规则。
- rule_001 的选择 ID 是 `rule_001`，其输出 ID 是 `rule_001_missing`。

规则概况：

- **rule_001**：按 day 收集预期问题，检查每个受试者缺少的问题记录，
  并将空答案记入 `detail.missing_records`。重复问题任一答案为空也会报告。
- **rule_002**：按受试者和 day 分组，跨问题计算样本标准差（`ddof=1`）；
  小于文件开头的 `STD_THRESHOLD=5` 时标记 `flatliners`。
  至少需要两个不同问题；重复问题的每条数值均参与计算。
  异常放在 `detail.anomalies`，数据问题放在 `detail.errors`。
- **rule_003**：示例规则，检查数值列中位数是否均不小于 0。
- **rule_004～rule_010**：占位规则，返回 `not_implemented`，尚未实施业务检查。

rule_001 和 rule_002 不另外按 study、leg 分组。rule_001 无法识别同一天
所有受试者都缺失的问题；预期问题来自当前输入，而非外部问卷清单。

## 4. API 使用方法

### POST /check：JSON

PowerShell 示例，先启动服务，再在另一个终端执行：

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

该示例结构校验通过，rule_001 通过，rule_002 报告标准差约 0.707 的异常。

### POST /check/csv：CSV 原始内容

文件使用 UTF-8 或 UTF-8 BOM 编码，首行为实际列名：

```csv
1_Study,2_Respondent Serial Number,3_Day,4_Leg,5_Dqs,6_Value
Demo,001,1,L,Q1,1
Demo,001,1,L,Q2,2
```

将文件保存为 `sample.csv` 后执行：

```powershell
curl.exe -X POST "http://127.0.0.1:8000/check/csv?rule_list=rule_001&rule_list=rule_002" -H "Content-Type: text/csv" --data-binary "@sample.csv"
```

该接口接收文件原始内容，不是 `multipart/form-data`，不要使用 `-F`。
多个规则使用重复查询参数；省略查询参数则执行全部规则。
CSV 使用 pandas 自动推断类型，纯数字形式的 ID 可能丢失前导零；
需要精确保留字符串 ID 时优先使用 JSON。

### 响应和错误处理

统一返回列表，每项包含 `rule_id`、`passed`、`severity`、`detail`；
`detail` 始终为字典。rule_001、rule_002 的 severity 固定为 error，
是否通过应检查 passed，而不是只看 severity。

| 情况 | 行为 |
|---|---|
| 缺必需列或必需列全空 | HTTP 200，仅返回失败的 `schema_check`，不运行规则 |
| 规则发现异常或数据不足 | HTTP 200，对应规则 `passed=false` |
| 结构通过后选择未知规则 | HTTP 400 |
| JSON 请求不符合请求模型 | HTTP 422 |
| CSV 为空、编码错误或无法解析 | HTTP 400 |
| 单条规则内部异常 | 包装成规则失败结果，详细异常写入日志 |

检查结果仅返回给调用方，不自动写入结果文件。

### POST /analysis：上传 CSV，下载 Excel

打开 `/docs` → **Analysis** → **Try it out**，上传 [analysis_sample.csv](data_example/analysis_sample.csv) 后点击 **Execute**，从响应下载 `questionnaire_analysis.xlsx`。

```powershell
curl.exe -f -F "file=@data_example\analysis_sample.csv;type=text/csv" "http://127.0.0.1:8000/analysis" -o questionnaire_analysis.xlsx
```

支持 UTF-8（可带 BOM）的分析宽表（首两列为 `2_Respondent Serial Number`、`4_Leg`，其余为 `Day{数字}_{题名}`）以及第 3 节的六列长表（每次仅一个 Study）。至少需要两个产品；受试者 ID 保留前导零。结果包含 `descriptive_statistics` 和 `significance_tests`，响应头 `X-Experiment-Type` 标注统计设计。无效数据返回 400，文件超过 5 MiB 返回 413。

本接口返回统计工作簿，不生成商业报表或数据库导出。启动后可运行 `.\.venv\Scripts\python.exe tests\smoke_analysis.py` 验证接口。

## 5. 恢复与测试状态

本次从本地 Git 提交 `84c64d8` 恢复 18 个原始 `.py` 文件，
未通过反编译重建，也未回滚分支或修改提交历史。

恢复后测试为 **8 项通过、5 项失败**。5 项失败使用旧规则断言：
4 项尚未适配 rule_001 的空答案检查，1 项仍检查 rule_002 的旧均值逻辑。
它们被原样恢复，尚未更新；不能将当前测试套件视为全部通过。

提交时请保留 `.py` 源文件，不要只提交 `.pyc` 缓存。
上传项目和参考数据前应确认访问权限及数据发布许可。
