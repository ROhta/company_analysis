import json
import os
import tempfile
import unittest

from jquants_client import CachingClient, JQuantsClient, JQuantsError


class FakeTransport:
    """(status, body) を順に返し、呼ばれたURL/ヘッダを記録するfake fetch。"""
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def __call__(self, url, headers):
        self.calls.append((url, headers))
        return self._responses.pop(0)


class TestJQuantsClient(unittest.TestCase):
    def test_requires_api_key(self):
        with self.assertRaises(JQuantsError):
            JQuantsClient(api_key="")

    def test_rejects_invalid_max_retries(self):
        with self.assertRaises(JQuantsError):
            JQuantsClient(api_key="KEY", max_retries=0)

    def test_rejects_negative_min_interval(self):
        with self.assertRaises(JQuantsError):
            JQuantsClient(api_key="KEY", min_interval=-1.0)

    def test_sends_x_api_key_header(self):
        t = FakeTransport([(200, json.dumps({"data": [{"Code": "1"}]}))])
        client = JQuantsClient(api_key="KEY", fetch=t)
        client.equities_master()
        _, headers = t.calls[0]
        self.assertEqual(headers.get("x-api-key"), "KEY")

    def test_follows_pagination(self):
        t = FakeTransport([
            (200, json.dumps({"data": [{"Code": "1"}], "pagination_key": "p2"})),
            (200, json.dumps({"data": [{"Code": "2"}]})),
        ])
        client = JQuantsClient(api_key="KEY", fetch=t)
        rows = client.fins_summary(date="2025-05-14")
        self.assertEqual([r["Code"] for r in rows], ["1", "2"])
        self.assertIn("pagination_key=p2", t.calls[1][0])

    def test_retries_on_429_then_succeeds(self):
        t = FakeTransport([
            (429, json.dumps({"message": "rate"})),
            (200, json.dumps({"data": [{"Code": "1"}]})),
        ])
        sleeps = []
        client = JQuantsClient(api_key="KEY", fetch=t, sleep=sleeps.append, min_interval=0)
        rows = client.bars_daily(code="86970", date="20260202")
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(sleeps), 1)

    def test_raises_with_api_message_on_error(self):
        t = FakeTransport([(403, json.dumps({"message": "not available on your subscription"}))])
        client = JQuantsClient(api_key="KEY", fetch=t)
        with self.assertRaises(JQuantsError) as ctx:
            client.fins_summary(code="86970")
        self.assertIn("subscription", str(ctx.exception))

    def test_raises_on_non_json_body(self):
        t = FakeTransport([(503, "<html>Service Unavailable</html>")])
        client = JQuantsClient(api_key="KEY", fetch=t)
        with self.assertRaises(JQuantsError):
            client.fins_summary()

    def test_raises_after_exhausting_retries(self):
        t = FakeTransport([(429, json.dumps({"message": "rate"})) for _ in range(3)])
        sleeps = []
        client = JQuantsClient(api_key="KEY", fetch=t, max_retries=3, sleep=sleeps.append,
                               min_interval=0)
        with self.assertRaises(JQuantsError):
            client.fins_summary()


class TestRequestPacing(unittest.TestCase):
    def test_paces_each_request_with_min_interval(self):
        t = FakeTransport([(200, json.dumps({"data": [{"Code": "1"}]}))])
        sleeps = []
        client = JQuantsClient(api_key="KEY", fetch=t, sleep=sleeps.append, min_interval=0.5)
        client.equities_master()
        self.assertIn(0.5, sleeps)
        self.assertEqual(sleeps, [0.5])

    def test_paces_each_page_during_pagination(self):
        t = FakeTransport([
            (200, json.dumps({"data": [{"Code": "1"}], "pagination_key": "p2"})),
            (200, json.dumps({"data": [{"Code": "2"}]})),
        ])
        sleeps = []
        client = JQuantsClient(api_key="KEY", fetch=t, sleep=sleeps.append, min_interval=0.5)
        client.fins_summary(date="2025-05-14")
        self.assertEqual(sleeps, [0.5, 0.5])

    def test_min_interval_zero_is_noop(self):
        t = FakeTransport([(200, json.dumps({"data": []}))])
        sleeps = []
        client = JQuantsClient(api_key="KEY", fetch=t, sleep=sleeps.append, min_interval=0)
        client.fins_summary(date="2025-05-14")
        self.assertEqual(sleeps, [])

    def test_default_min_interval_paces(self):
        t = FakeTransport([(200, json.dumps({"data": []}))])
        sleeps = []
        client = JQuantsClient(api_key="KEY", fetch=t, sleep=sleeps.append)
        client.fins_summary(date="2025-05-14")
        self.assertEqual(len(sleeps), 1)
        self.assertGreater(sleeps[0], 0)


class FakeInner:
    def __init__(self, summary_data=None, bars_data=None, raise_on_call=False):
        self._summary_data = summary_data or []
        self._bars_data = bars_data or []
        self._raise_on_call = raise_on_call
        self.fins_summary_count = 0
        self.bars_daily_count = 0
        self.equities_master_count = 0

    def fins_summary(self, date=None, **kwargs):
        self.fins_summary_count += 1
        if self._raise_on_call:
            raise JQuantsError("テストエラー")
        return self._summary_data

    def bars_daily(self, code, from_=None, to=None, **kwargs):
        self.bars_daily_count += 1
        if self._raise_on_call:
            raise JQuantsError("テストエラー")
        return self._bars_data

    def equities_master(self, **kwargs):
        self.equities_master_count += 1
        return [{"Code": "99990"}]


class TestCachingClient(unittest.TestCase):
    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.cache_dir = tmpdir.name
        self.summary_path = os.path.join(tmpdir.name, "summary", "2025-10-01.json")

    def test_caches_summary_on_first_call(self):
        inner = FakeInner(summary_data=[{"Code": "1"}])
        client = CachingClient(inner, self.cache_dir)
        for _ in range(2):
            self.assertEqual(client.fins_summary(date="2025-10-01"), [{"Code": "1"}])
        self.assertEqual(inner.fins_summary_count, 1)
        self.assertEqual(os.listdir(os.path.dirname(self.summary_path)), ["2025-10-01.json"])

    def test_corrupt_cache_is_treated_as_miss(self):
        os.makedirs(os.path.dirname(self.summary_path))
        with open(self.summary_path, "w", encoding="utf-8") as f:
            f.write("{壊れたJSON")
        inner = FakeInner(summary_data=[{"Code": "X"}])
        self.assertEqual(CachingClient(inner, self.cache_dir).fins_summary(date="2025-10-01"), [{"Code": "X"}])
        self.assertEqual(inner.fins_summary_count, 1)
        with open(self.summary_path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"Code": "X"}])

    def test_error_is_not_cached_and_can_resume(self):
        inner = FakeInner(raise_on_call=True)
        client = CachingClient(inner, self.cache_dir)
        with self.assertRaises(JQuantsError):
            client.fins_summary(date="2025-10-01")
        self.assertFalse(os.path.exists(self.summary_path))

        inner._raise_on_call = False
        inner._summary_data = [{"Code": "RESUME"}]
        self.assertEqual(client.fins_summary(date="2025-10-01"), [{"Code": "RESUME"}])
        self.assertTrue(os.path.exists(self.summary_path))

    def test_no_cache_when_date_is_none(self):
        inner = FakeInner(summary_data=[{"Code": "1"}])
        client = CachingClient(inner, self.cache_dir)
        client.fins_summary()
        client.fins_summary()
        self.assertEqual(inner.fins_summary_count, 2)

    def test_equities_master_always_calls_inner(self):
        inner = FakeInner()
        client = CachingClient(inner, self.cache_dir)
        client.equities_master()
        client.equities_master()
        self.assertEqual(inner.equities_master_count, 2)

    def test_bars_daily_caches_on_second_call(self):
        inner = FakeInner(bars_data=[{"Date": "2025-09-30", "C": 1000.0}])
        client = CachingClient(inner, self.cache_dir)
        first = client.bars_daily("86970", from_="20250901", to="20251031")
        self.assertEqual(client.bars_daily("86970", from_="20250901", to="20251031"), first)
        self.assertEqual(inner.bars_daily_count, 1)


if __name__ == "__main__":
    unittest.main()
