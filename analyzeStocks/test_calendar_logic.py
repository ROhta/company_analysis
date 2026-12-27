import datetime
import unittest

import calendar_logic as cl


class TestToFloat(unittest.TestCase):
    def test_parses_numeric_string(self):
        self.assertEqual(cl._to_float("175.0"), 175.0)

    def test_empty_and_dash_and_none_become_none(self):
        self.assertIsNone(cl._to_float(""))
        self.assertIsNone(cl._to_float("-"))
        self.assertIsNone(cl._to_float(None))

    def test_non_numeric_becomes_none(self):
        self.assertIsNone(cl._to_float("N/A"))

    def test_zero_is_valid(self):
        self.assertEqual(cl._to_float("0"), 0.0)
        self.assertEqual(cl._to_float(0), 0.0)


class TestTargetMonthHelpers(unittest.TestCase):
    def test_default_target_month_is_about_four_months_back(self):
        self.assertEqual(cl.default_target_month(datetime.date(2026, 5, 31)), "2026-01")
        self.assertEqual(cl.default_target_month(datetime.date(2026, 2, 15)), "2025-10")


class TestAnalyzeDrop(unittest.TestCase):
    def _series(self):
        return [
            {"Date": "2025-09-26", "C": 1636.0},
            {"Date": "2025-09-29", "C": 1610.0},
            {"Date": "2025-09-30", "C": 1520.0},
            {"Date": "2025-10-01", "C": 1490.0},
            {"Date": "2025-10-02", "C": None},
        ]

    def test_detects_drop(self):
        r = cl.analyze_drop(self._series(), datetime.date(2025, 9, 26), window=10, threshold=0.95)
        self.assertEqual(r.ref_close, 1636.0)
        self.assertEqual(r.min_close, 1490.0)
        self.assertEqual(r.min_date, datetime.date(2025, 10, 1))
        self.assertTrue(r.hit)
        self.assertEqual(r.window_used, 4)

    def test_no_hit_when_above_threshold(self):
        series = [{"Date": "2025-09-26", "C": 1000.0}, {"Date": "2025-09-29", "C": 990.0}]
        r = cl.analyze_drop(series, datetime.date(2025, 9, 26), window=10, threshold=0.95)
        self.assertFalse(r.hit)
        self.assertEqual(r.window_used, 1)

    def test_window_used_equals_window_when_enough_data(self):
        series = [{"Date": f"2025-09-2{d}", "C": float(1000 - d)}
                  for d in range(6)]
        r = cl.analyze_drop(series, datetime.date(2025, 9, 20), window=3, threshold=0.95)
        self.assertEqual(r.window_used, 3)

    def test_returns_none_when_kijitsu_missing(self):
        self.assertIsNone(
            cl.analyze_drop(self._series(), datetime.date(2025, 9, 25), window=10, threshold=0.95)
        )

    def test_window_limits_lookahead(self):
        r = cl.analyze_drop(self._series(), datetime.date(2025, 9, 26), window=1, threshold=0.95)
        self.assertEqual(r.min_close, 1610.0)
        self.assertFalse(r.hit)


class TestTradingDayBefore(unittest.TestCase):
    def test_8697_real_case(self):
        # 実データ: 9/22,24,25,26,29,30,10/1... 基準日9/30 → 指定日(2営業日前)=9/26
        trading_days = [datetime.date(2025, 9, d) for d in (22, 24, 25, 26, 29, 30)]
        trading_days += [datetime.date(2025, 10, d) for d in (1, 2, 3)]
        self.assertEqual(
            cl.trading_day_before(datetime.date(2025, 9, 30), trading_days, 2),
            datetime.date(2025, 9, 26),
        )

    def test_record_date_not_in_trading_days(self):
        # 8/31(2025)が日曜のケース: 取引日 8/27,28,29 → 8/31の2営業日前=8/28
        trading_days = [datetime.date(2025, 8, d) for d in (27, 28, 29)]
        self.assertEqual(
            cl.trading_day_before(datetime.date(2025, 8, 31), trading_days, 2),
            datetime.date(2025, 8, 28),
        )

    def test_strictly_before_the_date(self):
        days = [datetime.date(2025, 12, 26), datetime.date(2025, 12, 29), datetime.date(2025, 12, 30)]
        self.assertEqual(cl.trading_day_before(days[2], days, 1), days[1])
        self.assertEqual(cl.trading_day_before(datetime.date(2026, 1, 3), days, 1), days[2])

    def test_returns_none_when_insufficient_days(self):
        self.assertIsNone(
            cl.trading_day_before(datetime.date(2025, 9, 30), [datetime.date(2025, 9, 29)], 2)
        )


class TestDisclosureDates(unittest.TestCase):
    def test_first_date_is_month_end(self):
        dates = cl.disclosure_dates("2025-09")
        self.assertEqual(dates[0], "2025-09-30")  # 2025-09-30 は火曜

    def test_last_date_is_60_days_after_month_end(self):
        # 2025-09-30 + 60日 = 2025-11-29(土) → 直前の平日 2025-11-28(金)
        dates = cl.disclosure_dates("2025-09")
        self.assertEqual(dates[-1], "2025-11-28")

    def test_no_weekends(self):
        for s in cl.disclosure_dates("2025-09"):
            self.assertLess(datetime.date.fromisoformat(s).weekday(), 5, f"{s} は土日")

    def test_march_end_is_included(self):
        # 2025-03-31 は月曜 → 先頭
        dates = cl.disclosure_dates("2025-03")
        self.assertEqual(dates[0], "2025-03-31")
        # 2025-03-31 + 60日 = 2025-05-30 は金曜 → 末尾
        self.assertEqual(dates[-1], "2025-05-30")

    def test_count_is_44_for_sep2025(self):
        dates = cl.disclosure_dates("2025-09")
        self.assertEqual(len(dates), 44)


class TestDividendEvents(unittest.TestCase):
    def _rows(self):
        return [
            {"Code": "86970", "DocType": "FYFinancialStatements_Consolidated_IFRS",
             "CurPerType": "FY", "CurPerEn": "2025-03-31", "DivFY": "29.0", "Div2Q": "33.0"},
            {"Code": "86970", "DocType": "2QFinancialStatements_Consolidated_IFRS",
             "CurPerType": "2Q", "CurPerEn": "2025-09-30", "DivFY": "", "Div2Q": "25.0"},
            # 配当なし(予想修正など)は除外
            {"Code": "86970", "DocType": "EarnForecastRevision",
             "CurPerType": "FY", "CurPerEn": "2026-03-31", "DivFY": "", "Div2Q": ""},
            # FYだが期末配当が空 → 除外
            {"Code": "11110", "DocType": "FYFinancialStatements_Consolidated_JP",
             "CurPerType": "FY", "CurPerEn": "2025-03-31", "DivFY": "", "Div2Q": ""},
        ]

    def test_extracts_fy_and_2q_with_dividend(self):
        events = cl.dividend_events(self._rows())
        self.assertEqual(events, [("86970", datetime.date(2025, 3, 31)), ("86970", datetime.date(2025, 9, 30))])

    def test_excludes_non_dividend_rows(self):
        events = cl.dividend_events(self._rows())
        self.assertEqual(len(events), 2)
        self.assertNotIn("11110", {e.code for e in events})

    def test_dedupes_same_code_and_record_date(self):
        rows = self._rows() + [dict(self._rows()[0])]  # FY重複
        events = cl.dividend_events(rows)
        self.assertEqual(len(events), 2)

    def test_fy_zero_dividend_excluded(self):
        rows = [
            {"Code": "99990", "DocType": "FYFinancialStatements_Consolidated_JP",
             "CurPerType": "FY", "CurPerEn": "2025-03-31", "DivFY": "0", "Div2Q": ""},
        ]
        events = cl.dividend_events(rows)
        self.assertEqual(events, [])


class TestAnalyzeDropEdgeCases(unittest.TestCase):
    def test_returns_none_when_ref_close_is_zero_string(self):
        rows = [
            {"Date": "2025-09-26", "C": "0"},
            {"Date": "2025-09-29", "C": 1600.0},
        ]
        self.assertIsNone(
            cl.analyze_drop(rows, datetime.date(2025, 9, 26), window=10, threshold=0.95)
        )

    def test_returns_none_when_all_after_closes_are_null(self):
        rows = [
            {"Date": "2025-09-26", "C": 1636.0},
            {"Date": "2025-09-29", "C": None},
            {"Date": "2025-09-30", "C": None},
        ]
        self.assertIsNone(
            cl.analyze_drop(rows, datetime.date(2025, 9, 26), window=10, threshold=0.95)
        )


if __name__ == "__main__":
    unittest.main()
