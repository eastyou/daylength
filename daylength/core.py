# -*- coding: utf-8 -*-
"""daylength 核心模块：太阳赤纬、昼长、日出日落与练习题目生成。

这是一个教学简化天文模型，仅用于初中地理教学演示：
忽略大气折射与地球自转不均，太阳赤纬用余弦近似，
日出日落关于正午 12:00 对称，结果不用于精确天文计算。
"""

import datetime
import math
import random
from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "Question",
    "daylight_hours",
    "format_hours",
    "make_questions",
    "parse_date",
    "sun_declination",
    "sunrise_sunset",
    "year_day",
]

# 极昼极夜判定阈值，用于吸收边界处的浮点噪声
_POLAR_THRESHOLD = 1e-9
# MM-DD 形式缺省年份
_DEFAULT_YEAR = 2026

# 节气对应的固定日期（教学用，2026 年）
SEASON_DATES = [
    ("春分", "2026-03-20"),
    ("夏至", "2026-06-21"),
    ("秋分", "2026-09-22"),
    ("冬至", "2026-12-21"),
]

# 练习题目用到的城市与纬度
CITY_LATITUDES = [
    ("北京", 39.9),
    ("上海", 31.2),
    ("广州", 23.1),
    ("哈尔滨", 45.8),
    ("海口", 20.1),
    ("拉萨", 29.7),
]


@dataclass
class Question:
    """一道练习题目。kind 取值：calc / compare / polar / season。"""

    kind: str
    text: str
    answer: str


def _to_float(text: object, name: str) -> float:
    """把输入转成有限浮点数；bool、NaN、无穷大与无法转换的输入均拒绝。"""
    if isinstance(text, bool):
        raise ValueError("%s 必须是数值，不能是布尔值" % name)
    try:
        value = float(text)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ValueError("%s 必须是数值，收到：%r" % (name, text))
    if not math.isfinite(value):
        raise ValueError("%s 不能是 NaN 或无穷大" % name)
    return value


def _validate_latitude(value: object) -> float:
    """校验纬度：有限数值且在 -89.9..89.9 之间，返回 float。"""
    if isinstance(value, bool):
        raise ValueError("纬度必须是数值，不能是布尔值")
    if isinstance(value, (int, float)):
        lat = float(value)
    elif isinstance(value, str):
        lat = _to_float(value, "纬度")
    else:
        raise ValueError("纬度必须是数值，收到：%r" % (value,))
    if not math.isfinite(lat):
        raise ValueError("纬度不能是 NaN 或无穷大")
    if lat < -89.9 or lat > 89.9:
        raise ValueError("纬度必须在 -89.9 到 89.9 之间，收到：%s" % lat)
    return lat


def _validate_day(value: object) -> int:
    """校验年积日：1..366 的整数。"""
    if isinstance(value, bool):
        raise ValueError("年积日必须是整数，不能是布尔值")
    if isinstance(value, int):
        day = value
    elif isinstance(value, float):
        if not math.isfinite(value) or value != int(value):
            raise ValueError("年积日必须是整数，收到：%s" % value)
        day = int(value)
    elif isinstance(value, str):
        if not value.strip().isdigit():
            raise ValueError("年积日必须是整数，收到：%r" % (value,))
        day = int(value.strip())
    else:
        raise ValueError("年积日必须是整数，收到：%r" % (value,))
    if day < 1 or day > 366:
        raise ValueError("年积日必须在 1 到 366 之间，收到：%d" % day)
    return day


def _validate_count(value: object) -> int:
    """校验题目数量：1..50 的整数。"""
    if isinstance(value, bool):
        raise ValueError("数量必须是整数，不能是布尔值")
    if isinstance(value, int):
        count = value
    elif isinstance(value, str):
        if not value.strip().isdigit():
            raise ValueError("数量必须是整数，收到：%r" % (value,))
        count = int(value.strip())
    else:
        raise ValueError("数量必须是整数，收到：%r" % (value,))
    if count < 1 or count > 50:
        raise ValueError("数量必须在 1 到 50 之间，收到：%d" % count)
    return count


def _validate_seed(value: object) -> int:
    """校验随机种子：0..2**31-1 的整数。"""
    if isinstance(value, bool):
        raise ValueError("种子必须是整数，不能是布尔值")
    if isinstance(value, int):
        seed = value
    elif isinstance(value, str):
        if not value.strip().isdigit():
            raise ValueError("种子必须是整数，收到：%r" % (value,))
        seed = int(value.strip())
    else:
        raise ValueError("种子必须是整数，收到：%r" % (value,))
    if seed < 0 or seed > 2 ** 31 - 1:
        raise ValueError("种子必须在 0 到 2**31-1 之间，收到：%d" % seed)
    return seed


def _format_declination(delta: float) -> str:
    """把太阳赤纬格式化为带符号的度数，如 +23.44°。"""
    if abs(delta) < 0.005:
        return "+0.00°"
    return "%+.2f°" % delta


def _latitude_label(latitude: float) -> str:
    """把纬度格式化为带南北标识的标签，如 39.9°N、39.9°S、0°。"""
    lat = _validate_latitude(latitude)
    if abs(lat) < 1e-9:
        return "0°"
    if lat > 0:
        return "%.1f°N" % lat
    return "%.1f°S" % abs(lat)


def parse_date(text: str) -> str:
    """校验并规范化日期，支持 YYYY-MM-DD（含变体）与 MM-DD，返回 YYYY-MM-DD。

    用 datetime 校验闰年；年份必须在 1..9999；MM-DD 缺省年份为 2026。
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("日期不能为空")
    t = text.strip().replace("/", "-")
    parts = t.split("-")
    if len(parts) == 2:
        year = _DEFAULT_YEAR
        month_s, day_s = parts
    elif len(parts) == 3:
        year_s, month_s, day_s = parts
        if not year_s.isdigit():
            raise ValueError("年份必须是数字，收到：%r" % year_s)
        year = int(year_s)
    else:
        raise ValueError("日期格式应为 YYYY-MM-DD 或 MM-DD，收到：%r" % text)
    if not month_s.isdigit() or not day_s.isdigit():
        raise ValueError("日期中的月与日必须是数字，收到：%r" % text)
    month = int(month_s)
    day = int(day_s)
    if year < 1 or year > 9999:
        raise ValueError("年份必须在 1 到 9999 之间，收到：%d" % year)
    try:
        d = datetime.date(year, month, day)
    except ValueError:
        raise ValueError("不是合法日期（注意闰年）：%r" % text)
    return d.isoformat()


def year_day(date: str) -> int:
    """把日期字符串转成年积日（1 月 1 日 = 1），使用 datetime 的 tm_yday。"""
    iso = parse_date(date)
    d = datetime.date.fromisoformat(iso)
    return d.timetuple().tm_yday


def sun_declination(day_of_year: int) -> float:
    """教学简化模型的太阳赤纬（度）：δ = 23.44 × cos(2π × (N - 172) / 365.25)。"""
    n = _validate_day(day_of_year)
    return 23.44 * math.cos(2.0 * math.pi * (n - 172) / 365.25)


def daylight_hours(latitude: float, day_of_year: int) -> Tuple[float, str]:
    """计算昼长（小时）与状态，返回（昼长小时，状态字符串）。

    状态为 normal / polar_day / polar_night。判定阈值 1e-9：
    tanφ·tanδ > 1 → 极昼（昼长 24 小时）；tanφ·tanδ < -1 → 极夜（昼长 0）。
    """
    lat = _validate_latitude(latitude)
    n = _validate_day(day_of_year)
    delta = sun_declination(n)
    tan_phi = math.tan(math.radians(lat))
    tan_delta = math.tan(math.radians(delta))
    product = tan_phi * tan_delta
    if product > 1.0 + _POLAR_THRESHOLD:
        return 24.0, "polar_day"
    if product < -1.0 - _POLAR_THRESHOLD:
        return 0.0, "polar_night"
    arg = -product
    if arg > 1.0:
        arg = 1.0
    elif arg < -1.0:
        arg = -1.0
    hour_angle = math.degrees(math.acos(arg))
    hours = 2.0 * hour_angle / 15.0
    return hours, "normal"


def _format_clock(total_minutes: int) -> str:
    """把分钟数格式化为 HH:MM，允许 24:00。"""
    total = int(total_minutes)
    if total >= 1440:
        return "24:00"
    if total < 0:
        total = 0
    h = total // 60
    m = total % 60
    return "%02d:%02d" % (h, m)


def sunrise_sunset(latitude: float, day_of_year: int) -> Tuple[str, str, str, float, float]:
    """返回（日出时刻，日落时刻，状态，昼长小时，夜长小时）。

    时刻按正午 12:00 对称，四舍五入到分钟。
    """
    lat = _validate_latitude(latitude)
    n = _validate_day(day_of_year)
    hours, status = daylight_hours(lat, n)
    if status == "polar_day":
        return "00:00", "24:00", status, 24.0, 0.0
    if status == "polar_night":
        return "00:00", "00:00", status, 0.0, 24.0
    sunrise_min = int(round((12.0 - hours / 2.0) * 60.0))
    sunset_min = int(round((12.0 + hours / 2.0) * 60.0))
    return (
        _format_clock(sunrise_min),
        _format_clock(sunset_min),
        status,
        hours,
        24.0 - hours,
    )


def format_hours(hours: float) -> str:
    """把小时数格式化为「X 小时 Y 分」，四舍五入到分钟。"""
    if isinstance(hours, bool):
        raise ValueError("小时数必须是数值，不能是布尔值")
    try:
        h = float(hours)
    except (TypeError, ValueError):
        raise ValueError("小时数必须是数值，收到：%r" % (hours,))
    if not math.isfinite(h) or h < 0.0:
        raise ValueError("小时数必须是非负有限数，收到：%r" % (hours,))
    total = int(round(h * 60.0))
    hh = total // 60
    mm = total % 60
    return "%d 小时 %d 分" % (hh, mm)


def _random_date_text(rng: random.Random) -> str:
    """从 2026 年随机取一个日期（1 月 1 日..12 月 31 日）。"""
    day = rng.randint(1, 365)
    d = datetime.date(_DEFAULT_YEAR, 1, 1) + datetime.timedelta(days=day - 1)
    return d.isoformat()


def _make_calc_question(rng: random.Random) -> Question:
    """给日期纬度求昼长夜长。"""
    lat = round(rng.uniform(-55.0, 55.0), 1)
    date_text = _random_date_text(rng)
    sunrise, sunset, status, day_h, night_h = sunrise_sunset(lat, year_day(date_text))
    if status == "polar_day":
        answer = "极昼（昼长 24 小时，夜长 0 小时）"
    elif status == "polar_night":
        answer = "极夜（昼长 0 小时，夜长 24 小时）"
    else:
        answer = "昼长 %s，夜长 %s（日出 %s，日落 %s）" % (
            format_hours(day_h),
            format_hours(night_h),
            sunrise,
            sunset,
        )
    text = "某地纬度 %s，日期 %s，求该地当天的昼长与夜长。" % (
        _latitude_label(lat),
        date_text,
    )
    return Question("calc", text, answer)


def _make_compare_question(rng: random.Random) -> Question:
    """比较两个城市同一天的昼长。"""
    idx_a = rng.randrange(len(CITY_LATITUDES))
    idx_b = rng.randrange(len(CITY_LATITUDES))
    if idx_b == idx_a:
        idx_b = (idx_a + 1) % len(CITY_LATITUDES)
    city_a, lat_a = CITY_LATITUDES[idx_a]
    city_b, lat_b = CITY_LATITUDES[idx_b]
    date_text = SEASON_DATES[rng.randrange(len(SEASON_DATES))][1]
    day = year_day(date_text)
    hours_a = daylight_hours(lat_a, day)[0]
    hours_b = daylight_hours(lat_b, day)[0]
    if hours_a >= hours_b:
        text = "比较：%s（纬度 %.1f°）与 %s（纬度 %.1f°）在 %s 当天，哪座城市的昼长更长？" % (
            city_a,
            lat_a,
            city_b,
            lat_b,
            date_text,
        )
        answer = "%s 昼长更长（约 %s；%s 约 %s）" % (
            city_a,
            format_hours(hours_a),
            city_b,
            format_hours(hours_b),
        )
    else:
        text = "比较：%s（纬度 %.1f°）与 %s（纬度 %.1f°）在 %s 当天，哪座城市的昼长更长？" % (
            city_b,
            lat_b,
            city_a,
            lat_a,
            date_text,
        )
        answer = "%s 昼长更长（约 %s；%s 约 %s）" % (
            city_b,
            format_hours(hours_b),
            city_a,
            format_hours(hours_a),
        )
    return Question("compare", text, answer)


def _make_polar_question(rng: random.Random) -> Question:
    """判断极昼极夜。"""
    lat = round(rng.uniform(60.0, 89.9), 1)
    season, date_text = SEASON_DATES[rng.randrange(len(SEASON_DATES))]
    day = year_day(date_text)
    status = daylight_hours(lat, day)[1]
    if status == "polar_day":
        verdict = "极昼（太阳终日不落，昼长 24 小时）"
    elif status == "polar_night":
        verdict = "极夜（太阳终日不升，昼长 0 小时）"
    else:
        hours = daylight_hours(lat, day)[0]
        verdict = "正常昼夜交替（昼长 %s）" % format_hours(hours)
    text = "判断：纬度 %.1f° 在 %s（%s）当天，处于极昼、极夜还是正常昼夜交替？" % (
        lat,
        season,
        date_text,
    )
    return Question("polar", text, verdict)


def _make_season_question(rng: random.Random) -> Question:
    """按昼长反推季节。"""
    lat = round(rng.uniform(20.0, 50.0), 1)
    season, date_text = SEASON_DATES[rng.randrange(len(SEASON_DATES))]
    day = year_day(date_text)
    hours = daylight_hours(lat, day)[0]
    if hours > 13.0:
        season_answer = "夏季（昼长明显大于 12 小时，太阳直射北半球）"
    elif hours < 11.0:
        season_answer = "冬季（昼长明显小于 12 小时，太阳直射南半球）"
    else:
        season_answer = "春季或秋季（昼长接近 12 小时，昼夜基本平分）"
    text = "某地纬度 %.1f°，测得当天昼长 %s，该地最可能处于什么季节？" % (
        lat,
        format_hours(hours),
    )
    return Question("season", text, season_answer)


def make_questions(count: int, seed: int) -> List[Question]:
    """按 seed 生成 count 道混合练习题目，同 seed 结果一致。

    题型混合：给日期纬度求昼长夜长 / 比较两个城市昼长 / 判断极昼极夜 / 按昼长反推季节。
    """
    n = _validate_count(count)
    s = _validate_seed(seed)
    rng = random.Random(s)
    kinds = ("calc", "compare", "polar", "season")
    questions = []
    for i in range(n):
        kind = kinds[i % len(kinds)]
        if kind == "calc":
            questions.append(_make_calc_question(rng))
        elif kind == "compare":
            questions.append(_make_compare_question(rng))
        elif kind == "polar":
            questions.append(_make_polar_question(rng))
        else:
            questions.append(_make_season_question(rng))
    return questions
