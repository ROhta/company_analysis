import csv
import io
import os
import tempfile
import unittest
import unittest.mock
import urllib.error
from contextlib import redirect_stderr, redirect_stdout

import screen_dividend_drop as sdd
from jquants_client import JQuantsError

MASTER = [{"Code": "86970", "CoName": "テスト社", "MktNm": "プライム"}]
CSV_HEADER = ["コード", "銘柄名", "市場", "指定日"]


def summary_row(code):
    return {"Code": code, "DocType": "2QFinancialStatements_Consolidated_IFRS",
            "CurPerType": "2Q", "CurPerEn": "2025-09-30", "DivFY": "", "Div2Q": "25.0"}


def bars(*closes):
    """指定日 2025-09-26 の2営業日前から始まる株価。"""
    dates = ["2025-09-24", "2025-09-25", "2025-09-26", "2025-09-29", "2025-09-30", "2025-10-01"]
    return [{"Date": date, "C": close} for date, close in zip(dates, closes)]


DROPPING = bars(1700.0, 1690.0, 1636.0, 1610.0, 1520.0, 1490.0)


class FakeClient:
    """開示日 2025-10-01 に summary を返す。error を渡すと fins_summary が送出する。"""

    def __init__(self, summary=(), master=(), bars=None, error=None):
        self._summary = list(summary)
        self._master = list(master)
        self._bars = bars or {}
        self._error = error
        self.bars_daily_count = 0

    def fins_summary(self, *, date):
        if self._error:
            raise self._error
        return self._summary if date == "2025-10-01" else []

    def equities_master(self):
        return self._master

    def bars_daily(self, code, from_=None, to=None):
        self.bars_daily_count += 1
        return self._bars.get(code, [])


def dropping_client():
    return FakeClient([summary_row("86970")], MASTER, {"86970": DROPPING})


def run(client, **kwargs):
    """(hits, stdout, stderr) を返す。"""
    with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
        hits = sdd.run(client, "2025-09", threshold=0.95, window=10, **kwargs)
    return hits, out.getvalue(), err.getvalue()


def main(client, *argv, **kwargs):
    """(終了コード, stderr) を返す。client はインスタンスか、試行ごとに順に使うリスト。"""
    clients = client if isinstance(client, list) else [client]
    with unittest.mock.patch.object(sdd, "JQuantsClient", side_effect=clients), \
            redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
        code = sdd.main(["--month", "2025-09", "--no-cache", *argv], **kwargs)
    return code, err.getvalue()


class TestRun(unittest.TestCase):
    def test_finds_dropping_stock(self):
        hits, out, _ = run(dropping_client())
        self.assertEqual([(h["code"], h["kijitsu"]) for h in hits], [("86970", "2025-09-26")])
        self.assertIn("テスト社", out)

    def test_no_hit_when_no_drop(self):
        client = FakeClient([summary_row("86970")], MASTER, {"86970": bars(1700.0, 1690.0, 1636.0, 1600.0)})
        self.assertEqual(run(client)[0], [])

    def test_no_events_skips_equities_master(self):
        client = FakeClient()
        client.equities_master = unittest.mock.Mock()
        self.assertEqual(run(client)[0], [])
        client.equities_master.assert_not_called()

    def test_ignores_events_of_other_months(self):
        client = FakeClient([{**summary_row("86970"), "CurPerEn": "2025-08-31"}], MASTER, {"86970": DROPPING})
        self.assertEqual(run(client)[0], [])
        self.assertEqual(client.bars_daily_count, 0)

    def test_limit_caps_candidates(self):
        master = [{"Code": code, "CoName": code, "MktNm": "プライム"} for code in ("10001", "10002")]
        for limit, expected in [(1, 1), (None, 2)]:
            with self.subTest(limit=limit):
                client = FakeClient([summary_row("10001"), summary_row("10002")], master)
                run(client, limit=limit)
                self.assertEqual(client.bars_daily_count, expected)

    def test_window_short_warn_on_stderr(self):
        client = FakeClient([summary_row("86970")], MASTER, {"86970": bars(1700.0, 1690.0, 1636.0, 1400.0)})
        self.assertRegex(run(client)[2], r"\[warn\] 86970 .*1 日のみ")

    def test_growth_market_stock_excluded(self):
        master = [*MASTER, {"Code": "99990", "CoName": "グロース社", "MktNm": "グロース"}]
        client = FakeClient([summary_row("86970"), summary_row("99990")], master,
                            {"86970": DROPPING, "99990": DROPPING})
        self.assertEqual([h["code"] for h in run(client)[0]], ["86970"])

    def test_bars_empty_skips_with_warn(self):
        hits, _, err = run(FakeClient([summary_row("86970")], MASTER))
        self.assertEqual(hits, [])
        self.assertIn("[warn] 86970", err)

    def test_errors_propagate(self):
        with self.assertRaises(JQuantsError):
            run(FakeClient(error=JQuantsError("範囲外")))
        with self.assertRaises(JQuantsError):
            run(FakeClient([summary_row("86970")], master=[]))

    def test_out_of_coverage_scan_date_stops_gracefully(self):
        class EdgeClient(FakeClient):
            def fins_summary(self, *, date):
                if date >= "2025-10-02":
                    raise JQuantsError("Your subscription covers the following dates: 2024-01-01 ~ 2025-10-01.")
                return super().fins_summary(date=date)

        hits, _, err = run(EdgeClient([summary_row("86970")], MASTER, {"86970": DROPPING}))
        self.assertIn("データ提供範囲外", err)
        self.assertEqual([h["code"] for h in hits], ["86970"])


class TestMain(unittest.TestCase):
    def test_csv_option_writes_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "hits.csv")
            self.assertEqual(main(dropping_client(), "--csv", path)[0], 0)
            with open(path, "rb") as f:
                self.assertTrue(f.read().startswith(b"\xef\xbb\xbf"), "BOM が見つかりません")
            with open(path, newline="", encoding="utf-8-sig") as f:
                self.assertEqual(list(csv.reader(f)), [CSV_HEADER, ["86970", "テスト社", "プライム", "2025-09-26"]])

    def test_csv_write_failure_returns_one(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            self.assertEqual(main(dropping_client(), "--csv", tmpdir)[0], 1)

    def test_max_rps_zero_is_allowed(self):
        self.assertEqual(main(dropping_client(), "--max-rps", "0")[0], 0)

    def test_permanent_error_returns_one(self):
        self.assertEqual(main(FakeClient(error=JQuantsError("テストエラー")))[0], 1)

    def test_network_error_is_retryable(self):
        self.assertEqual(main(FakeClient(error=urllib.error.URLError("timeout")))[0], 2)

    def test_rate_limit_hint_without_cache(self):
        code, err = main(FakeClient(error=JQuantsError("Rate limit exceeded. Please try again later.")))
        self.assertEqual(code, 2)
        self.assertRegex(err, r"\[hint\].*最初から.*再開")

    def test_retry_loops_until_success(self):
        clients = [FakeClient(error=JQuantsError("Rate limit exceeded.")), FakeClient()]
        sleeps = []
        self.assertEqual(main(clients, "--retry", "--retry-wait", "1", sleep=sleeps.append)[0], 0)
        self.assertEqual(sleeps, [1])

    def test_retry_stops_on_permanent_error(self):
        sleeps = []
        client = FakeClient(error=JQuantsError("その他の恒久エラー"))
        self.assertEqual(main(client, "--retry", sleep=sleeps.append)[0], 1)
        self.assertEqual(sleeps, [])

    def test_invalid_arguments_are_rejected(self):
        for argv in (["--limit", "-1"], ["--max-rps", "-1"], ["--window", "0"], ["--threshold", "0"], ["--retry-wait", "-1"],
                     ["--month", "2025-13"], ["--month", "2025/09"], ["--month", "garbage"], ["--month", "2025-9"]):
            with self.subTest(argv), self.assertRaises(SystemExit):
                main(FakeClient(), *argv)


if __name__ == "__main__":
    unittest.main()
