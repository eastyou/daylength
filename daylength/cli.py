# -*- coding: utf-8 -*-
"""daylength 命令行入口：calc / season / compare / daynight / sheet / demo。

成功返回 0；输入非法或写文件失败返回 2；argparse 参数错误退出码 2。
"""

import argparse
import sys
from typing import List, Optional, Sequence

from . import core
from .core import (
    SEASON_DATES,
    _format_declination,
    _latitude_label,
    format_hours,
    make_questions,
    parse_date,
    sun_declination,
    sunrise_sunset,
    year_day,
)
from .render import render_chart, render_demo, render_sheet

__all__ = ["main"]


def _ensure_utf8_console() -> None:
    """尽量把 stdout/stderr 设为 UTF-8，失败时静默忽略。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except (ValueError, OSError, AttributeError):
            pass


def _build_parser() -> argparse.ArgumentParser:
    """构造命令行参数解析器。"""
    parser = argparse.ArgumentParser(
        prog="daylength",
        description="初中地理：昼夜长短与日出日落（教学简化天文模型，忽略大气折射与地球自转不均）",
    )
    sub = parser.add_subparsers(dest="command", metavar="命令")

    calc = sub.add_parser("calc", help="计算某日期某纬度的日出、日落、昼长与夜长")
    calc.add_argument("--date", required=True, help="日期，YYYY-MM-DD 或 MM-DD（缺省年份 2026）")
    calc.add_argument("--latitude", required=True, help="纬度，-89.9 到 89.9")

    season = sub.add_parser("season", help="输出春分、夏至、秋分、冬至四日的昼长对照表")
    season.add_argument("--latitude", required=True, help="纬度，-89.9 到 89.9")

    compare = sub.add_parser("compare", help="多日期逐行对比日出日落与昼长夜长")
    compare.add_argument("--dates", required=True, help="逗号分隔的日期列表，如 2026-03-20,2026-06-21")
    compare.add_argument("--latitude", required=True, help="纬度，-89.9 到 89.9")

    daynight = sub.add_parser("daynight", help="生成全年昼长变化曲线 HTML（SVG）")
    daynight.add_argument("--latitude", required=True, help="主纬度，-89.9 到 89.9")
    daynight.add_argument("--latitudes", default="", help="额外对比纬度，逗号分隔，如 0,40,60")
    daynight.add_argument("-o", "--output", required=True, help="输出 HTML 文件路径")

    sheet = sub.add_parser("sheet", help="生成 A4 练习纸 HTML")
    sheet.add_argument("--count", default="8", help="题目数量，1 到 50")
    sheet.add_argument("--seed", default="1", help="随机种子，0 到 2**31-1")
    sheet.add_argument("-o", "--output", required=True, help="输出 HTML 文件路径")
    sheet.add_argument("--answers", action="store_true", help="附带答案页")

    demo = sub.add_parser("demo", help="生成公式卡片、昼长随纬度变化示意与季节示例页")
    demo.add_argument("-o", "--output", required=True, help="输出 HTML 文件路径")

    return parser


def _parse_dates(text: str) -> List[str]:
    """解析逗号分隔的日期列表并逐项校验。"""
    parts = [p.strip() for p in text.split(",") if p.strip()]
    if not parts:
        raise ValueError("日期列表不能为空")
    if len(parts) > 20:
        raise ValueError("日期数量不能超过 20 个")
    return [parse_date(p) for p in parts]


def _write_html(path: str, content: str) -> None:
    """以 UTF-8 写入 HTML 文件，OSError 转成中文 ValueError。"""
    if not path or not path.strip():
        raise ValueError("输出文件路径不能为空")
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    except OSError as exc:
        raise ValueError("无法写入文件 %s：%s" % (path, exc))


def _print_day_row(iso: str, lat: float) -> None:
    """按状态打印一行日出日落与昼长夜长。"""
    sunrise, sunset, status, day_h, night_h = sunrise_sunset(lat, year_day(iso))
    if status == "polar_day":
        print("日出 00:00，日落 24:00（极昼），夜长 %s" % format_hours(night_h))
    elif status == "polar_night":
        print("日出 00:00，日落 00:00（极夜，昼长 0），夜长 %s" % format_hours(night_h))
    else:
        print(
            "日出 %s，日落 %s，昼长 %s，夜长 %s"
            % (sunrise, sunset, format_hours(day_h), format_hours(night_h))
        )


def _run_calc(args: argparse.Namespace) -> int:
    """calc：单日期单纬度计算。"""
    iso = parse_date(args.date)
    lat = core._validate_latitude(args.latitude)
    delta = sun_declination(year_day(iso))
    print("日期：%s，纬度：%s" % (iso, _latitude_label(lat)))
    print("太阳赤纬：%s" % _format_declination(delta))
    _print_day_row(iso, lat)
    return 0


def _run_season(args: argparse.Namespace) -> int:
    """season：四节气昼长对照表。"""
    lat = core._validate_latitude(args.latitude)
    print("节气对照表（纬度 %s，教学简化模型）" % _latitude_label(lat))
    print("%s\t%s\t%s\t%s\t%s\t%s" % ("节气", "日期", "日出", "日落", "昼长", "夜长"))
    for name, date_text in SEASON_DATES:
        iso = parse_date(date_text)
        sunrise, sunset, status, day_h, night_h = sunrise_sunset(lat, year_day(iso))
        if status == "polar_day":
            sunrise_s, sunset_s, day_str, night_str = "00:00", "24:00", "24 小时 0 分", "0 小时 0 分"
        elif status == "polar_night":
            sunrise_s, sunset_s, day_str, night_str = "00:00", "00:00", "0 小时 0 分", "24 小时 0 分"
        else:
            sunrise_s, sunset_s = sunrise, sunset
            day_str, night_str = format_hours(day_h), format_hours(night_h)
        print("%s\t%s\t%s\t%s\t%s\t%s" % (name, iso, sunrise_s, sunset_s, day_str, night_str))
    return 0


def _run_compare(args: argparse.Namespace) -> int:
    """compare：多日期逐行对比。"""
    lat = core._validate_latitude(args.latitude)
    dates = _parse_dates(args.dates)
    print("%s\t%s\t%s\t%s\t%s\t%s" % ("日期", "日出", "日落", "昼长", "夜长", "状态"))
    for iso in dates:
        sunrise, sunset, status, day_h, night_h = sunrise_sunset(lat, year_day(iso))
        if status == "polar_day":
            sunrise_s, sunset_s, day_str, night_str, status_cn = (
                "00:00",
                "24:00",
                "24 小时 0 分",
                "0 小时 0 分",
                "极昼",
            )
        elif status == "polar_night":
            sunrise_s, sunset_s, day_str, night_str, status_cn = (
                "00:00",
                "00:00",
                "0 小时 0 分",
                "24 小时 0 分",
                "极夜",
            )
        else:
            sunrise_s, sunset_s, day_str, night_str, status_cn = (
                sunrise,
                sunset,
                format_hours(day_h),
                format_hours(night_h),
                "正常",
            )
        print(
            "%s\t%s\t%s\t%s\t%s\t%s"
            % (iso, sunrise_s, sunset_s, day_str, night_str, status_cn)
        )
    return 0


def _run_daynight(args: argparse.Namespace) -> int:
    """daynight：全年昼长变化曲线。"""
    lat = core._validate_latitude(args.latitude)
    extras = []
    for item in args.latitudes.split(","):
        item = item.strip()
        if not item:
            continue
        extras.append(core._validate_latitude(item))
    if len(extras) > 10:
        raise ValueError("对比纬度数量不能超过 10 个")
    content = render_chart(lat, extras)
    _write_html(args.output, content)
    print("已生成：%s" % args.output)
    return 0


def _run_sheet(args: argparse.Namespace) -> int:
    """sheet：A4 练习纸。"""
    count = core._validate_count(args.count)
    seed = core._validate_seed(args.seed)
    questions = make_questions(count, seed)
    content = render_sheet(questions, args.answers)
    _write_html(args.output, content)
    note = "，含答案页" if args.answers else ""
    print("已生成：%s（题目 %d 道%s）" % (args.output, count, note))
    return 0


def _run_demo(args: argparse.Namespace) -> int:
    """demo：教学演示页。"""
    content = render_demo()
    _write_html(args.output, content)
    print("已生成：%s" % args.output)
    return 0


def _run(args: argparse.Namespace) -> int:
    """根据子命令分发执行。"""
    command = args.command
    if command == "calc":
        return _run_calc(args)
    if command == "season":
        return _run_season(args)
    if command == "compare":
        return _run_compare(args)
    if command == "daynight":
        return _run_daynight(args)
    if command == "sheet":
        return _run_sheet(args)
    if command == "demo":
        return _run_demo(args)
    raise ValueError("请指定子命令：calc / season / compare / daynight / sheet / demo")


def main(argv: Optional[Sequence[str]] = None) -> int:
    """daylength 命令行入口。成功返回 0；输入非法或写文件失败返回 2。"""
    _ensure_utf8_console()
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (TypeError, ValueError) as exc:
        print("错误：%s" % exc, file=sys.stderr)
        return 2
