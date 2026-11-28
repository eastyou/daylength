# -*- coding: utf-8 -*-
"""daylength 单元测试：仅用 unittest 标准库。"""

import contextlib
import datetime
import html.parser
import io
import math
import os
import tempfile
import unittest

import daylength
from daylength import cli
from daylength import core
from daylength import render


def _run_main(argv):
    """调用 cli.main 并捕获 stdout / stderr，返回（退出码，stdout，stderr）。"""
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


def _assert_parses(html_text):
    """断言 HTML 文本能被 html.parser 解析而不抛异常。"""
    parser = html.parser.HTMLParser()
    parser.feed(html_text)
    parser.close()


class TestYearDay(unittest.TestCase):
    """年积日转换。"""

    def test_new_year_day(self):
        self.assertEqual(core.year_day("2026-01-01"), 1)

    def test_summer_solstice_day(self):
        self.assertEqual(core.year_day("2026-06-21"), 172)

    def test_winter_solstice_day(self):
        self.assertEqual(core.year_day("2026-12-21"), 355)

    def test_common_year_last_day(self):
        self.assertEqual(core.year_day("2026-12-31"), 365)

    def test_leap_year_last_day(self):
        self.assertEqual(core.year_day("2024-12-31"), 366)

    def test_leap_february(self):
        self.assertEqual(core.year_day("2024-02-29"), 60)

    def test_invalid_date_raises(self):
        with self.assertRaises(ValueError):
            core.year_day("2025-02-29")


class TestSunDeclination(unittest.TestCase):
    """太阳赤纬公式。"""

    def test_solstice_positive(self):
        self.assertAlmostEqual(core.sun_declination(172), 23.44, places=2)

    def test_solstice_negative(self):
        self.assertAlmostEqual(core.sun_declination(355), -23.44, places=1)

    def test_equinox_near_zero(self):
        self.assertLess(abs(core.sun_declination(79)), 1.0)

    def test_first_day_in_range(self):
        delta = core.sun_declination(1)
        self.assertTrue(-23.44 <= delta <= 23.44)

    def test_last_leap_day_in_range(self):
        delta = core.sun_declination(366)
        self.assertTrue(-23.44 <= delta <= 23.44)

    def test_zero_day_raises(self):
        with self.assertRaises(ValueError):
            core.sun_declination(0)

    def test_negative_day_raises(self):
        with self.assertRaises(ValueError):
            core.sun_declination(-5)

    def test_too_large_day_raises(self):
        with self.assertRaises(ValueError):
            core.sun_declination(367)

    def test_float_day_raises(self):
        with self.assertRaises(ValueError):
            core.sun_declination(172.5)


class TestDaylightHours(unittest.TestCase):
    """昼长计算与极昼极夜判定。"""

    def test_equator_constant_twelve(self):
        hours, status = core.daylight_hours(0, 100)
        self.assertAlmostEqual(hours, 12.0, places=6)
        self.assertEqual(status, "normal")

    def test_equator_any_day_twelve(self):
        for n in (1, 172, 355, 366):
            hours, _ = core.daylight_hours(0, n)
            self.assertAlmostEqual(hours, 12.0, places=6)

    def test_beijing_summer_solstice(self):
        hours, status = core.daylight_hours(39.9, 172)
        self.assertEqual(status, "normal")
        self.assertTrue(14.5 <= hours <= 15.2, hours)

    def test_beijing_winter_solstice(self):
        hours, status = core.daylight_hours(39.9, 355)
        self.assertEqual(status, "normal")
        self.assertTrue(8.5 <= hours <= 9.7, hours)

    def test_polar_day_north_summer(self):
        hours, status = core.daylight_hours(70, 172)
        self.assertEqual(hours, 24.0)
        self.assertEqual(status, "polar_day")

    def test_polar_night_north_winter(self):
        hours, status = core.daylight_hours(70, 355)
        self.assertEqual(hours, 0.0)
        self.assertEqual(status, "polar_night")

    def test_polar_day_south_winter(self):
        hours, status = core.daylight_hours(-70, 355)
        self.assertEqual(hours, 24.0)
        self.assertEqual(status, "polar_day")

    def test_polar_night_south_summer(self):
        hours, status = core.daylight_hours(-70, 172)
        self.assertEqual(hours, 0.0)
        self.assertEqual(status, "polar_night")

    def test_arctic_circle_summer_normal(self):
        hours, status = core.daylight_hours(66.5, 172)
        self.assertEqual(status, "normal")
        self.assertTrue(23.0 <= hours <= 24.0, hours)

    def test_arctic_circle_winter_short(self):
        hours, status = core.daylight_hours(66.5, 355)
        self.assertEqual(status, "normal")
        self.assertTrue(0.3 <= hours <= 1.0, hours)

    def test_high_latitude_summer_polar_day(self):
        hours, status = core.daylight_hours(89.9, 172)
        self.assertEqual(hours, 24.0)
        self.assertEqual(status, "polar_day")

    def test_latitude_too_large_raises(self):
        with self.assertRaises(ValueError):
            core.daylight_hours(90, 172)

    def test_latitude_negative_too_large_raises(self):
        with self.assertRaises(ValueError):
            core.daylight_hours(-90, 172)

    def test_latitude_nan_raises(self):
        with self.assertRaises(ValueError):
            core.daylight_hours(float("nan"), 172)

    def test_latitude_inf_raises(self):
        with self.assertRaises(ValueError):
            core.daylight_hours(float("inf"), 172)

    def test_latitude_bool_raises(self):
        with self.assertRaises(ValueError):
            core.daylight_hours(True, 172)

    def test_invalid_day_raises(self):
        with self.assertRaises(ValueError):
            core.daylight_hours(39.9, 400)


class TestSunriseSunset(unittest.TestCase):
    """日出日落时刻与状态。"""

    def test_beijing_summer_times(self):
        sunrise, sunset, status, day_h, night_h = core.sunrise_sunset(39.9, 172)
        self.assertEqual(sunrise, "04:35")
        self.assertEqual(sunset, "19:25")
        self.assertEqual(status, "normal")
        self.assertAlmostEqual(day_h + night_h, 24.0, places=6)

    def test_equator_times(self):
        sunrise, sunset, status, day_h, night_h = core.sunrise_sunset(0, 100)
        self.assertEqual(sunrise, "06:00")
        self.assertEqual(sunset, "18:00")
        self.assertEqual(status, "normal")
        self.assertAlmostEqual(day_h, 12.0, places=6)

    def test_polar_day_times(self):
        sunrise, sunset, status, day_h, night_h = core.sunrise_sunset(70, 172)
        self.assertEqual(sunrise, "00:00")
        self.assertEqual(sunset, "24:00")
        self.assertEqual(status, "polar_day")
        self.assertEqual(day_h, 24.0)
        self.assertEqual(night_h, 0.0)

    def test_polar_night_times(self):
        sunrise, sunset, status, day_h, night_h = core.sunrise_sunset(70, 355)
        self.assertEqual(sunrise, "00:00")
        self.assertEqual(sunset, "00:00")
        self.assertEqual(status, "polar_night")
        self.assertEqual(day_h, 0.0)
        self.assertEqual(night_h, 24.0)

    def test_minute_rounding(self):
        # 12 小时整：06:00 / 18:00
        sunrise, sunset, status, _, _ = core.sunrise_sunset(0, 1)
        self.assertEqual((sunrise, sunset, status), ("06:00", "18:00", "normal"))

    def test_southern_hemisphere_winter_short(self):
        sunrise, sunset, status, day_h, _ = core.sunrise_sunset(-39.9, 172)
        self.assertEqual(status, "normal")
        self.assertTrue(8.5 <= day_h <= 9.7, day_h)
        self.assertLess(sunrise, sunset)

    def test_night_complement(self):
        sunrise, sunset, status, day_h, night_h = core.sunrise_sunset(39.9, 200)
        self.assertEqual(status, "normal")
        self.assertAlmostEqual(day_h + night_h, 24.0, places=6)


class TestFormatHours(unittest.TestCase):
    """小时数格式化。"""

    def test_typical_afternoon(self):
        self.assertEqual(core.format_hours(14.83), "14 小时 50 分")

    def test_night_hours(self):
        self.assertEqual(core.format_hours(9.17), "9 小时 10 分")

    def test_exact_twelve(self):
        self.assertEqual(core.format_hours(12.0), "12 小时 0 分")

    def test_zero(self):
        self.assertEqual(core.format_hours(0.0), "0 小时 0 分")

    def test_twenty_four(self):
        self.assertEqual(core.format_hours(24.0), "24 小时 0 分")

    def test_negative_raises(self):
        with self.assertRaises(ValueError):
            core.format_hours(-1.0)

    def test_nan_raises(self):
        with self.assertRaises(ValueError):
            core.format_hours(float("nan"))

    def test_bool_raises(self):
        with self.assertRaises(ValueError):
            core.format_hours(True)


class TestParseDate(unittest.TestCase):
    """日期解析与校验。"""

    def test_month_day_default_year(self):
        self.assertEqual(core.parse_date("06-21"), "2026-06-21")

    def test_month_day_single_digit(self):
        self.assertEqual(core.parse_date("6-21"), "2026-06-21")

    def test_full_date(self):
        self.assertEqual(core.parse_date("2026-06-21"), "2026-06-21")

    def test_full_date_variant(self):
        self.assertEqual(core.parse_date("2026-6-21"), "2026-06-21")

    def test_slash_separator(self):
        self.assertEqual(core.parse_date("2026/06/21"), "2026-06-21")

    def test_slash_separator_month_day(self):
        self.assertEqual(core.parse_date("6/21"), "2026-06-21")

    def test_leap_day_valid(self):
        self.assertEqual(core.parse_date("2024-02-29"), "2024-02-29")

    def test_leap_day_invalid(self):
        with self.assertRaises(ValueError):
            core.parse_date("2025-02-29")

    def test_leap_day_default_year_invalid(self):
        with self.assertRaises(ValueError):
            core.parse_date("02-29")

    def test_invalid_month(self):
        with self.assertRaises(ValueError):
            core.parse_date("2026-13-01")

    def test_invalid_day(self):
        with self.assertRaises(ValueError):
            core.parse_date("02-30")

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            core.parse_date("")

    def test_garbage_raises(self):
        with self.assertRaises(ValueError):
            core.parse_date("abc")

    def test_year_zero_raises(self):
        with self.assertRaises(ValueError):
            core.parse_date("0000-06-21")

    def test_year_too_large_raises(self):
        with self.assertRaises(ValueError):
            core.parse_date("10000-06-21")

    def test_non_string_raises(self):
        with self.assertRaises(ValueError):
            core.parse_date(None)


class TestMakeQuestions(unittest.TestCase):
    """练习题目生成。"""

    def test_default_params(self):
        questions = core.make_questions(8, 1)
        self.assertEqual(len(questions), 8)

    def test_min_count(self):
        self.assertEqual(len(core.make_questions(1, 0)), 1)

    def test_max_count(self):
        self.assertEqual(len(core.make_questions(50, 7)), 50)

    def test_count_zero_raises(self):
        with self.assertRaises(ValueError):
            core.make_questions(0, 1)

    def test_count_too_large_raises(self):
        with self.assertRaises(ValueError):
            core.make_questions(51, 1)

    def test_count_negative_raises(self):
        with self.assertRaises(ValueError):
            core.make_questions(-1, 1)

    def test_seed_negative_raises(self):
        with self.assertRaises(ValueError):
            core.make_questions(8, -1)

    def test_seed_too_large_raises(self):
        with self.assertRaises(ValueError):
            core.make_questions(8, 2 ** 31)

    def test_seed_upper_bound_ok(self):
        self.assertEqual(len(core.make_questions(4, 2 ** 31 - 1)), 4)

    def test_seed_reproducible(self):
        a = core.make_questions(8, 1)
        b = core.make_questions(8, 1)
        self.assertEqual([(q.text, q.answer) for q in a], [(q.text, q.answer) for q in b])

    def test_different_seed_differs(self):
        a = core.make_questions(8, 1)
        b = core.make_questions(8, 2)
        self.assertNotEqual([(q.text, q.answer) for q in a], [(q.text, q.answer) for q in b])

    def test_all_kinds_present(self):
        kinds = {q.kind for q in core.make_questions(8, 3)}
        self.assertEqual(kinds, {"calc", "compare", "polar", "season"})

    def test_answers_nonempty(self):
        for q in core.make_questions(8, 5):
            self.assertTrue(q.text.strip())
            self.assertTrue(q.answer.strip())


class TestRender(unittest.TestCase):
    """HTML/SVG 渲染。"""

    def test_chart_single_curve(self):
        out = render.render_chart(39.9, [])
        _assert_parses(out)
        self.assertIn("<svg", out)
        self.assertIn("最长日", out)
        self.assertIn("最短日", out)

    def test_chart_multi_curves(self):
        out = render.render_chart(39.9, [0, 40, 60])
        _assert_parses(out)
        self.assertIn("纬度 0°", out)
        self.assertIn("纬度 40.0°N", out)
        self.assertIn("纬度 60.0°N", out)

    def test_chart_month_labels(self):
        out = render.render_chart(0, [])
        for m in range(1, 13):
            self.assertIn("%d月" % m, out)

    def test_chart_invalid_latitude_raises(self):
        with self.assertRaises(ValueError):
            render.render_chart(91.0, [])

    def test_chart_invalid_extra_raises(self):
        with self.assertRaises(ValueError):
            render.render_chart(39.9, [200.0])

    def test_chart_equator_annotation(self):
        out = render.render_chart(0, [])
        self.assertIn("12 小时 0 分", out)

    def test_sheet_basic(self):
        questions = core.make_questions(8, 1)
        out = render.render_sheet(questions, False)
        _assert_parses(out)
        self.assertIn("昼夜长短练习纸", out)
        self.assertNotIn("参考答案", out)

    def test_sheet_answers_page(self):
        questions = core.make_questions(8, 1)
        out = render.render_sheet(questions, True)
        _assert_parses(out)
        self.assertIn("参考答案", out)

    def test_sheet_empty_raises(self):
        with self.assertRaises(ValueError):
            render.render_sheet([], True)

    def test_sheet_escapes_html(self):
        q = core.Question("calc", "1 < 2 与 <script>alert(1)</script>", "答案 & 内容")
        out = render.render_sheet([q], True)
        self.assertNotIn("<script>", out)
        self.assertIn("&lt;script&gt;", out)
        self.assertIn("&amp;", out)

    def test_demo_renders(self):
        out = render.render_demo()
        _assert_parses(out)
        self.assertIn("太阳赤纬", out)
        self.assertIn("昼长随纬度变化", out)

    def test_demo_escapes_comparison_operators(self):
        out = render.render_demo()
        self.assertIn("&gt;", out)
        self.assertIn("&lt;", out)


class TestCli(unittest.TestCase):
    """命令行行为。"""

    def test_help_exits_zero(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as cm:
                cli.main(["--help"])
        self.assertEqual(cm.exception.code, 0)
        self.assertIn("usage", out.getvalue())

    def test_no_args_returns_2(self):
        code, _, err = _run_main([])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_calc_valid(self):
        code, out, _ = _run_main(["calc", "--date", "2026-06-21", "--latitude", "39.9"])
        self.assertEqual(code, 0)
        self.assertIn("日出 04:35", out)
        self.assertIn("日落 19:25", out)
        self.assertIn("14 小时 50 分", out)

    def test_calc_invalid_latitude_returns_2(self):
        code, _, err = _run_main(["calc", "--date", "2026-06-21", "--latitude", "95"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_calc_invalid_date_returns_2(self):
        code, _, err = _run_main(["calc", "--date", "2025-02-29", "--latitude", "39.9"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_calc_polar_day_output(self):
        code, out, _ = _run_main(["calc", "--date", "2026-06-21", "--latitude", "70"])
        self.assertEqual(code, 0)
        self.assertIn("极昼", out)

    def test_calc_polar_night_output(self):
        code, out, _ = _run_main(["calc", "--date", "2026-12-21", "--latitude", "70"])
        self.assertEqual(code, 0)
        self.assertIn("极夜", out)

    def test_calc_nan_latitude_returns_2(self):
        code, _, err = _run_main(["calc", "--date", "2026-06-21", "--latitude", "nan"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_season_valid(self):
        code, out, _ = _run_main(["season", "--latitude", "39.9"])
        self.assertEqual(code, 0)
        for name in ("春分", "夏至", "秋分", "冬至"):
            self.assertIn(name, out)

    def test_season_invalid_latitude_returns_2(self):
        code, _, err = _run_main(["season", "--latitude", "abc"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_compare_valid(self):
        code, out, _ = _run_main(
            ["compare", "--dates", "2026-03-20,2026-06-21", "--latitude", "39.9"]
        )
        self.assertEqual(code, 0)
        self.assertIn("2026-03-20", out)
        self.assertIn("2026-06-21", out)

    def test_compare_empty_dates_returns_2(self):
        code, _, err = _run_main(["compare", "--dates", "  ,  ", "--latitude", "39.9"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_compare_invalid_date_returns_2(self):
        code, _, err = _run_main(["compare", "--dates", "2026-13-01", "--latitude", "39.9"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_daynight_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "chart.html")
            code, out, _ = _run_main(
                ["daynight", "--latitude", "39.9", "--latitudes", "0,40,60", "-o", target]
            )
            self.assertEqual(code, 0)
            self.assertTrue(os.path.exists(target))
            with open(target, encoding="utf-8") as f:
                _assert_parses(f.read())

    def test_daynight_bad_extra_returns_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "chart.html")
            code, _, err = _run_main(
                ["daynight", "--latitude", "39.9", "--latitudes", "0,999", "-o", target]
            )
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_daynight_bad_output_dir_returns_2(self):
        code, _, err = _run_main(
            ["daynight", "--latitude", "39.9", "-o", "/nonexistent_dir_xyz/a.html"]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_sheet_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "sheet.html")
            code, out, _ = _run_main(["sheet", "--count", "8", "--seed", "1", "-o", target])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.exists(target))
            with open(target, encoding="utf-8") as f:
                _assert_parses(f.read())

    def test_sheet_answers_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "sheet.html")
            code, out, _ = _run_main(
                ["sheet", "--count", "8", "--seed", "1", "-o", target, "--answers"]
            )
            self.assertEqual(code, 0)
            with open(target, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("参考答案", content)

    def test_sheet_count_invalid_returns_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "sheet.html")
            code, _, err = _run_main(["sheet", "--count", "0", "-o", target])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_sheet_seed_invalid_returns_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "sheet.html")
            code, _, err = _run_main(["sheet", "--seed", "99999999999", "-o", target])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_demo_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "demo.html")
            code, out, _ = _run_main(["demo", "-o", target])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.exists(target))
            with open(target, encoding="utf-8") as f:
                _assert_parses(f.read())

    def test_same_seed_same_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            t1 = os.path.join(tmp, "a.html")
            t2 = os.path.join(tmp, "b.html")
            self.assertEqual(_run_main(["sheet", "-o", t1, "--seed", "1"])[0], 0)
            self.assertEqual(_run_main(["sheet", "-o", t2, "--seed", "1"])[0], 0)
            with open(t1, encoding="utf-8") as f1, open(t2, encoding="utf-8") as f2:
                self.assertEqual(f1.read(), f2.read())


class TestApi(unittest.TestCase):
    """包导出与版本。"""

    def test_version(self):
        self.assertEqual(daylength.__version__, "0.1.0")

    def test_exports(self):
        for name in (
            "year_day",
            "sun_declination",
            "daylight_hours",
            "sunrise_sunset",
            "format_hours",
            "parse_date",
            "make_questions",
            "render_chart",
            "render_sheet",
            "render_demo",
            "Question",
        ):
            self.assertTrue(hasattr(daylength, name), name)

    def test_known_value_beijing(self):
        hours, status = core.daylight_hours(39.9, 172)
        self.assertEqual(status, "normal")
        self.assertAlmostEqual(hours, 14.8, delta=0.3)


if __name__ == "__main__":
    unittest.main()
