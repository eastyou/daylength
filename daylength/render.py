# -*- coding: utf-8 -*-
"""daylength 渲染模块：全年昼长曲线（SVG）、A4 练习纸与教学演示页。

HTML/SVG 一律字符串拼接，文本用 html.escape 转义，不使用 xml.etree。
"""

import datetime
import html
from typing import List, Sequence

from .core import (
    Question,
    SEASON_DATES,
    _format_declination,
    _latitude_label,
    _validate_latitude,
    daylight_hours,
    format_hours,
    sun_declination,
    sunrise_sunset,
    year_day,
)

__all__ = ["render_chart", "render_demo", "render_sheet"]


def _page(title: str, body: str) -> str:
    """包装完整 HTML 页面。"""
    style = (
        "body{font-family:'PingFang SC','Microsoft YaHei',sans-serif;"
        "margin:24px;color:#222;background:#fff}"
        "h1{font-size:24px}h2{font-size:19px;margin-top:28px}"
        "table{border-collapse:collapse}th,td{border:1px solid #bbb;padding:4px 10px;text-align:center}"
        ".sheet{width:210mm;min-height:297mm;margin:0 auto;padding:18mm 16mm;box-sizing:border-box}"
        ".q{margin:16px 0;padding:12px;border:1px solid #ccc;border-radius:6px}"
        ".q .text{font-size:15px;line-height:1.7}.q .answer{margin-top:6px;color:#155}"
        ".blank{margin-top:34px;border-bottom:1px dashed #999}"
        ".answer-page{border-top:2px solid #444;margin-top:30px;padding-top:18px}"
        ".card{display:inline-block;width:250px;margin:10px;padding:14px;border:1px solid #ddd;"
        "border-radius:8px;vertical-align:top}"
        ".card h3{margin:0 0 8px;font-size:16px}"
        ".page-break{page-break-before:always}"
    )
    return (
        "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n"
        "<meta charset=\"utf-8\">\n<title>%s</title>\n<style>%s</style>\n"
        "</head>\n<body>\n%s\n</body>\n</html>\n" % (html.escape(title), style, body)
    )


def _day_label(day_of_year: int) -> str:
    """把年积日（2026 年）转成「M月D日」标签。"""
    d = datetime.date(2026, 1, 1) + datetime.timedelta(days=day_of_year - 1)
    return "%d月%d日" % (d.month, d.day)


def render_chart(latitude: float, extra_latitudes: Sequence[float]) -> str:
    """生成全年昼长变化曲线页面（SVG）。

    x 轴 1–12 月，y 轴昼长小时，标注主纬度的最长日与最短日；
    extra_latitudes 非空时画多条曲线对比。
    """
    lat = _validate_latitude(latitude)
    extras: List[float] = []
    for item in extra_latitudes:
        extras.append(_validate_latitude(item))
    latitudes = [lat] + extras

    width, height = 760, 430
    margin_l, margin_r, margin_t, margin_b = 60, 20, 30, 50
    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b
    days = list(range(1, 366))
    colors = ["#d33", "#2a7", "#38f", "#e82", "#7a3", "#b5b"]

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d">' % (width, height, width, height)
    ]
    # y 轴网格线与刻度（0/6/12/18/24 小时）
    for hour in (0, 6, 12, 18, 24):
        y = margin_t + (24.0 - hour) / 24.0 * plot_h
        svg.append(
            '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#ddd"/>'
            % (margin_l, y, margin_l + plot_w, y)
        )
        svg.append(
            '<text x="%d" y="%.1f" font-size="12" text-anchor="end">%dh</text>'
            % (margin_l - 8, y + 4, hour)
        )
    # x 轴月份刻度
    month_start_days = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]
    for m, start_day in enumerate(month_start_days, start=1):
        x = margin_l + (start_day - 1) / 364.0 * plot_w
        svg.append(
            '<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#ddd"/>'
            % (x, margin_t, x, margin_t + plot_h)
        )
        svg.append(
            '<text x="%.1f" y="%d" font-size="12" text-anchor="middle">%d月</text>'
            % (x, margin_t + plot_h + 20, m)
        )
    # 轴标题
    svg.append(
        '<text x="%.1f" y="%d" font-size="13" text-anchor="middle">月份</text>'
        % (margin_l + plot_w / 2, height - 6)
    )
    svg.append(
        '<text x="20" y="%d" font-size="13" text-anchor="middle">昼长（小时）</text>'
        % (margin_t + plot_h / 2)
    )
    # 曲线
    for i, item in enumerate(latitudes):
        points = []
        for d in days:
            hours = daylight_hours(item, d)[0]
            x = margin_l + (d - 1) / 364.0 * plot_w
            y = margin_t + (24.0 - hours) / 24.0 * plot_h
            points.append("%.1f,%.1f" % (x, y))
        color = colors[i % len(colors)]
        svg.append(
            '<polyline points="%s" fill="none" stroke="%s" stroke-width="2"/>'
            % (" ".join(points), color)
        )
    # 主纬度的最长日与最短日标注
    hours_list = [daylight_hours(lat, d)[0] for d in days]
    max_day = days[hours_list.index(max(hours_list))]
    min_day = days[hours_list.index(min(hours_list))]
    for n, prefix in ((max_day, "最长日"), (min_day, "最短日")):
        x = margin_l + (n - 1) / 364.0 * plot_w
        y = margin_t + (24.0 - daylight_hours(lat, n)[0]) / 24.0 * plot_h
        label = "%s %s %s" % (prefix, _day_label(n), format_hours(daylight_hours(lat, n)[0]))
        svg.append('<circle cx="%.1f" cy="%.1f" r="3.5" fill="#d33"/>' % (x, y))
        svg.append(
            '<text x="%.1f" y="%.1f" font-size="12" fill="#333">%s</text>'
            % (x + 8, y - 8, html.escape(label))
        )
    svg.append("</svg>")

    legend = []
    for i, item in enumerate(latitudes):
        color = colors[i % len(colors)]
        legend.append(
            '<span style="color:%s">■ 纬度 %s</span>' % (color, html.escape(_latitude_label(item)))
        )
    body = [
        "<h1>全年昼长变化曲线（教学简化天文模型）</h1>",
        "".join(svg),
        "<p>%s</p>" % "　".join(legend),
        "<p>模型说明：忽略大气折射与地球自转不均，太阳赤纬用余弦近似，"
        "日出日落关于正午 12:00 对称，仅供教学演示。</p>",
    ]
    return _page("全年昼长变化曲线", "".join(body))


def render_sheet(questions: Sequence[Question], answers: bool) -> str:
    """生成 A4 练习纸 HTML；answers 为 True 时附带答案页。"""
    qlist = list(questions)
    if not qlist:
        raise ValueError("题目列表不能为空")
    body = [
        '<div class="sheet">',
        "<h1>昼夜长短练习纸</h1>",
        "<p>姓名：__________　班级：__________　日期：__________</p>",
    ]
    for i, q in enumerate(qlist, start=1):
        body.append(
            '<div class="q"><div class="text">%d. %s</div><div class="blank"></div></div>'
            % (i, html.escape(q.text))
        )
    body.append("</div>")
    if answers:
        body.append('<div class="page-break"></div><div class="sheet answer-page"><h2>参考答案</h2>')
        for i, q in enumerate(qlist, start=1):
            body.append(
                '<div class="q"><div class="text">%d. %s</div><div class="answer">答：%s</div></div>'
                % (i, html.escape(q.text), html.escape(q.answer))
            )
        body.append("</div>")
    return _page("昼夜长短练习纸", "".join(body))


def render_demo() -> str:
    """生成教学演示页：公式卡片、昼长随纬度变化示意图（SVG）与季节示例。"""
    cards = [
        (
            "太阳赤纬公式",
            "δ = 23.44 × cos(2π × (N - 172) / 365.25)（度）",
            "N 为年积日，1 月 1 日 = 1。夏至 N ≈ 172 时 δ ≈ +23.44°，冬至 N ≈ 355 时 δ ≈ -23.44°。",
        ),
        (
            "昼长公式",
            "H = arccos(-tanφ × tanδ)，昼长 T = 2H / 15（小时）",
            "φ 为纬度。tanφ·tanδ > 1 → 极昼（T = 24 小时）；tanφ·tanδ < -1 → 极夜（T = 0 小时），判定阈值 1e-9。",
        ),
        (
            "教学简化说明",
            "忽略大气折射与地球自转不均",
            "太阳赤纬用余弦近似，日出日落关于正午 12:00 对称，结果仅供初中地理教学演示。",
        ),
    ]
    body = ["<h1>昼夜长短演示（教学简化天文模型）</h1>", "<h2>公式卡片</h2>"]
    for title, formula, note in cards:
        body.append(
            '<div class="card"><h3>%s</h3><p>%s</p><p>%s</p></div>'
            % (html.escape(title), html.escape(formula), html.escape(note))
        )

    # 昼长随纬度变化示意图：夏至与冬至两条曲线，x 轴纬度 -89.9..89.9，y 轴 0..24 小时
    width, height = 760, 430
    margin_l, margin_r, margin_t, margin_b = 60, 20, 30, 50
    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d">' % (width, height, width, height)
    ]
    for hour in (0, 6, 12, 18, 24):
        y = margin_t + (24.0 - hour) / 24.0 * plot_h
        svg.append(
            '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#ddd"/>'
            % (margin_l, y, margin_l + plot_w, y)
        )
        svg.append(
            '<text x="%d" y="%.1f" font-size="12" text-anchor="end">%dh</text>'
            % (margin_l - 8, y + 4, hour)
        )
    for lat_tick in (-60, -30, 0, 30, 60):
        x = margin_l + (lat_tick - (-89.9)) / 179.8 * plot_w
        svg.append(
            '<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#ddd"/>'
            % (x, margin_t, x, margin_t + plot_h)
        )
        svg.append(
            '<text x="%.1f" y="%d" font-size="12" text-anchor="middle">%d°</text>'
            % (x, margin_t + plot_h + 20, lat_tick)
        )
    svg.append(
        '<text x="%.1f" y="%d" font-size="13" text-anchor="middle">纬度</text>'
        % (margin_l + plot_w / 2, height - 6)
    )
    svg.append(
        '<text x="20" y="%d" font-size="13" text-anchor="middle">昼长（小时）</text>'
        % (margin_t + plot_h / 2)
    )
    lats = [i / 10.0 for i in range(-899, 900)]  # -89.9 .. 89.9，步长 0.1
    curve_colors = {"夏至（2026-06-21）": "#d33", "冬至（2026-12-21）": "#38f"}
    for label, day in (("夏至（2026-06-21）", 172), ("冬至（2026-12-21）", 355)):
        points = []
        for la in lats:
            hours = daylight_hours(la, day)[0]
            x = margin_l + (la - (-89.9)) / 179.8 * plot_w
            y = margin_t + (24.0 - hours) / 24.0 * plot_h
            points.append("%.1f,%.1f" % (x, y))
        color = curve_colors[label]
        svg.append(
            '<polyline points="%s" fill="none" stroke="%s" stroke-width="2"/>'
            % (" ".join(points), color)
        )
    svg.append("</svg>")
    legend = [
        '<span style="color:#d33">■ 夏至（2026-06-21）</span>',
        '<span style="color:#38f">■ 冬至（2026-12-21）</span>',
    ]
    body.append("<h2>昼长随纬度变化示意图</h2>")
    body.append("".join(svg))
    body.append("<p>%s</p>" % "　".join(legend))

    # 季节示例表
    body.append("<h2>季节示例</h2>")
    body.append(
        "<table><tr><th>城市</th><th>节气</th><th>日期</th><th>日出</th>"
        "<th>日落</th><th>昼长</th><th>夜长</th><th>状态</th></tr>"
    )
    for city, lat in (("北京", 39.9), ("赤道", 0.0), ("北极圈内（70°N）", 70.0)):
        for season, date_text in SEASON_DATES:
            sunrise, sunset, status, day_h, night_h = sunrise_sunset(lat, year_day(date_text))
            if status == "polar_day":
                day_str, night_str, sunrise_s, sunset_s, status_cn = (
                    "24 小时 0 分",
                    "0 小时 0 分",
                    "00:00",
                    "24:00",
                    "极昼",
                )
            elif status == "polar_night":
                day_str, night_str, sunrise_s, sunset_s, status_cn = (
                    "0 小时 0 分",
                    "24 小时 0 分",
                    "00:00",
                    "00:00",
                    "极夜",
                )
            else:
                day_str, night_str, sunrise_s, sunset_s, status_cn = (
                    format_hours(day_h),
                    format_hours(night_h),
                    sunrise,
                    sunset,
                    "正常",
                )
            body.append(
                "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                "<td>%s</td><td>%s</td><td>%s</td></tr>"
                % (
                    html.escape(city),
                    season,
                    date_text,
                    sunrise_s,
                    sunset_s,
                    day_str,
                    night_str,
                    status_cn,
                )
            )
    body.append("</table>")
    body.append(
        "<p>太阳赤纬示例：%s（夏至）、%s（冬至）。</p>"
        % (
            _format_declination(sun_declination(172)),
            _format_declination(sun_declination(355)),
        )
    )
    return _page("昼夜长短演示", "".join(body))
