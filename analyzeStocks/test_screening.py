import unittest

import screening
from jquants_client import JQuantsError


class FakeClient:
    def __init__(self, master):
        self._master = master

    def equities_master(self):
        return self._master


class TestLoadMarketIndex(unittest.TestCase):
    MASTER = [
        {"Code": "1", "CoName": "A社", "MktNm": "プライム"},
        {"Code": "2", "CoName": "B社", "MktNm": "スタンダード"},
        {"Code": "3", "CoName": "C社", "MktNm": "グロース"},
    ]

    def test_keeps_all_markets_by_default(self):
        self.assertEqual(set(screening.load_market_index(FakeClient(self.MASTER))), {"1", "2", "3"})

    def test_keeps_only_given_markets(self):
        index = screening.load_market_index(FakeClient(self.MASTER), ("プライム", "スタンダード"))
        self.assertEqual(index, {"1": ("A社", "プライム"), "2": ("B社", "スタンダード")})

    def test_empty_universe_raises(self):
        with self.assertRaises(JQuantsError):
            screening.load_market_index(FakeClient([]))


class TestResolveMinInterval(unittest.TestCase):
    def test_uses_plan_rate(self):
        for plan, rps in [("free", 0.08), ("light", 0.9), ("standard", 1.8), ("premium", 8.0)]:
            with self.subTest(plan):
                self.assertAlmostEqual(screening.resolve_min_interval(plan, None), 1 / rps)

    def test_max_rps_overrides_plan(self):
        self.assertAlmostEqual(screening.resolve_min_interval("free", 2.0), 0.5)

    def test_max_rps_zero_disables_pacing(self):
        self.assertEqual(screening.resolve_min_interval("free", 0.0), 0.0)


if __name__ == "__main__":
    unittest.main()
