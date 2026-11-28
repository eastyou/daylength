# daylength

[![CI](https://github.com/eastyou/daylength/actions/workflows/ci.yml/badge.svg)](https://github.com/eastyou/daylength/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-brightgreen.svg)](pyproject.toml)

daylength 是一个面向初中地理教学的命令行工具，用于演示昼夜长短与日出日落的变化规律。

本项目是教学简化天文模型：忽略大气折射与地球自转不均，太阳赤纬用余弦近似，日出日落关于正午 12:00 对称。计算结果仅供课堂演示与理解概念，不用于精确天文计算。

太阳赤纬公式：δ = 23.44 × cos(2π × (N - 172) / 365.25)（度），其中 N 为年积日（1 月 1 日 = 1），夏至 N≈172 时 δ≈+23.44°，冬至 N≈355 时 δ≈-23.44°。

昼长公式：时角 H = arccos(-tan φ × tan δ)，昼长 T = 2H / 15（小时），φ 为纬度。当 tanφ·tanδ > 1 判定为极昼（昼长 24 小时），tanφ·tanδ < -1 判定为极夜（昼长 0 小时），判定阈值 1e-9。

## 特性

- 计算任意日期与纬度的日出、日落、昼长与夜长，支持极昼与极夜判定
- 输出春分、夏至、秋分、冬至四节气的昼长对照表（season）
- 多日期逐行对比（compare），便于观察昼长的季节变化
- 生成全年昼长变化曲线（SVG 图表，daynight），支持多纬度曲线对比
- 生成 A4 练习纸 HTML（sheet），四种题型混合，可选答案页，同 seed 结果可复现
- 生成公式卡片、昼长随纬度变化示意图与季节示例的演示页（demo）
- 全部使用 Python 标准库，零第三方依赖，兼容 Python 3.9

## 安装

项目无需安装第三方依赖，把仓库目录加入 Python 路径即可：

```bash
cd daylength
pip install -e .        # 可选：安装 daylength 命令
```

也可以不安装，直接用模块方式运行：

```bash
cd daylength
python3 -m daylength --help
```

## 使用

```bash
# 计算夏至北京（纬度 39.9）的日出日落与昼长夜长
python3 -m daylength calc --date 2026-06-21 --latitude 39.9
```

真实运行输出：

```
日期：2026-06-21，纬度：39.9°N
太阳赤纬：+23.44°
日出 04:35，日落 19:25，昼长 14 小时 50 分，夜长 9 小时 10 分
```

日期支持 MM-DD 形式（缺省年份 2026）：

```bash
python3 -m daylength calc --date 06-21 --latitude 39.9
```

极昼与极夜示例（纬度 70°N）：

```
日期：2026-06-21，纬度：70.0°N
太阳赤纬：+23.44°
日出 00:00，日落 24:00（极昼），夜长 0 小时 0 分

日期：2026-12-21，纬度：70.0°N
太阳赤纬：-23.44°
日出 00:00，日落 00:00（极夜，昼长 0），夜长 24 小时 0 分
```

四节气对照表：

```bash
python3 -m daylength season --latitude 39.9
```

真实运行输出：

```
节气对照表（纬度 39.9°N，教学简化模型）
节气	日期	日出	日落	昼长	夜长
春分	2026-03-20	06:02	17:58	11 小时 55 分	12 小时 5 分
夏至	2026-06-21	04:35	19:25	14 小时 50 分	9 小时 10 分
秋分	2026-09-22	06:02	17:58	11 小时 55 分	12 小时 5 分
冬至	2026-12-21	07:25	16:35	9 小时 10 分	14 小时 50 分
```

多日期对比：

```bash
python3 -m daylength compare --dates 2026-03-20,2026-06-21 --latitude 39.9
```

真实运行输出：

```
日期	日出	日落	昼长	夜长	状态
2026-03-20	06:02	17:58	11 小时 55 分	12 小时 5 分	正常
2026-06-21	04:35	19:25	14 小时 50 分	9 小时 10 分	正常
```

全年昼长变化曲线（SVG，可加 --latitudes 画多曲线对比）：

```bash
python3 -m daylength daynight --latitude 39.9 --latitudes 0,40,60 -o chart.html
```

真实运行输出：

```
已生成：chart.html
```

A4 练习纸（可选答案页）：

```bash
python3 -m daylength sheet --count 8 --seed 1 -o sheet.html --answers
```

真实运行输出：

```
已生成：sheet.html（题目 8 道，含答案页）
```

教学演示页：

```bash
python3 -m daylength demo -o demo.html
```

真实运行输出：

```
已生成：demo.html
```

### 参数

| 子命令 | 参数 | 说明 | 默认值 |
| --- | --- | --- | --- |
| calc | --date | 日期，YYYY-MM-DD 或 MM-DD（缺省年份 2026） | 必填 |
| calc | --latitude | 纬度，-89.9 到 89.9 | 必填 |
| season | --latitude | 纬度，-89.9 到 89.9 | 必填 |
| compare | --dates | 逗号分隔的日期列表（最多 20 个） | 必填 |
| compare | --latitude | 纬度，-89.9 到 89.9 | 必填 |
| daynight | --latitude | 主纬度，-89.9 到 89.9 | 必填 |
| daynight | --latitudes | 额外对比纬度，逗号分隔，如 0,40,60（最多 10 个） | 空 |
| daynight | -o, --output | 输出 HTML 文件路径 | 必填 |
| sheet | --count | 题目数量，1 到 50 | 8 |
| sheet | --seed | 随机种子，0 到 2**31-1 | 1 |
| sheet | -o, --output | 输出 HTML 文件路径 | 必填 |
| sheet | --answers | 附带答案页 | 否 |
| demo | -o, --output | 输出 HTML 文件路径 | 必填 |

### 退出码

| 退出码 | 含义 |
| --- | --- |
| 0 | 执行成功 |
| 2 | 输入非法（日期、纬度、数量、种子等校验失败）或写文件失败 |

## 作为库使用

```python
from daylength import (
    daylight_hours,
    format_hours,
    make_questions,
    parse_date,
    sun_declination,
    sunrise_sunset,
    year_day,
)

# 年积日与太阳赤纬
n = year_day("2026-06-21")          # 172
delta = sun_declination(n)          # ≈ 23.44 度

# 昼长（小时）与状态
hours, status = daylight_hours(39.9, 172)
print(hours, status)                # ≈ 14.83，normal

# 日出日落
sunrise, sunset, status, day_h, night_h = sunrise_sunset(39.9, 172)
print(sunrise, sunset)              # 04:35，19:25

# 小时数格式化
print(format_hours(14.83))          # 14 小时 50 分

# 练习题目
questions = make_questions(count=8, seed=1)
for q in questions:
    print(q.kind, q.text, q.answer)
```

## 开发与测试

仅用 unittest 标准库，共 114 个测试方法，覆盖正常值、边界（0 / 负数 / 超范围 / 空输入 / 未知名称）、main 返回 2 且 stderr 含「错误：」、HTML/SVG 可被 html.parser 解析、seed 可复现、全部子命令。

```bash
cd daylength
python3 -m unittest discover -s tests -v
```

已知值验证（写入测试断言）：

- 夏至北京（纬度约 39.9）：昼长约 14.8 小时（14 小时 50 分左右）
- 赤道（纬度 0）：全年昼长约 12 小时
- 纬度 0 时任意日期昼长约为 12 小时

## License

[MIT](LICENSE) © 2026 eastyou
