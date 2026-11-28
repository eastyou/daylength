# -*- coding: utf-8 -*-
"""daylength：初中地理，昼夜长短与日出日落（教学简化天文模型）。

忽略大气折射与地球自转不均，太阳赤纬用余弦近似，日出日落关于正午
12:00 对称，结果仅供教学演示，不用于精确天文计算。
"""

from .core import (
    Question,
    daylight_hours,
    format_hours,
    make_questions,
    parse_date,
    sun_declination,
    sunrise_sunset,
    year_day,
)
from .render import render_chart, render_demo, render_sheet

__version__ = "0.1.0"

__all__ = [
    "Question",
    "daylight_hours",
    "format_hours",
    "make_questions",
    "parse_date",
    "render_chart",
    "render_demo",
    "render_sheet",
    "sun_declination",
    "sunrise_sunset",
    "year_day",
    "__version__",
]
