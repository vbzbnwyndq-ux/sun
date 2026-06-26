from __future__ import annotations

import unittest

from ifin_app.config import Settings
from ifin_app.ifin_client import IfinClient, parse_trade_time


class FakeIfinClient(IfinClient):
    def __init__(self, records: list[dict]) -> None:
        super().__init__(Settings(access_token="test-token"))
        self.records = records

    def validate_live_config(self) -> None:
        pass

    def _resolve_stocks(self, terms: list[str]) -> list[dict]:
        return [{"symbol": "600519", "name": "贵州茅台", "ths_code": "600519.SH"}]

    def _post_json(self, path: str, body: dict) -> dict:
        self.last_body = body
        return {"data": self.records}


class CallAuctionDisplayTests(unittest.TestCase):
    def test_keeps_0915_series_when_call_auction_indicator_exists(self) -> None:
        client = FakeIfinClient([
            {"thscode": "600519.SH", "time": "2026-06-26 09:20:00", "BBI": 10, "close": 100},
            {"thscode": "600519.SH", "time": "2026-06-26 09:31:00", "BBI": 11, "close": 101},
        ])

        row = client.fetch_high_frequency_snapshot("2026-06-26", ["600519"])["results"][0]

        self.assertTrue(row["has_call_auction_values"])
        self.assertEqual(row["display_starttime"], "09:15:00")
        self.assertEqual([point["time"] for point in row["series"]["bbi"]], ["2026-06-26 09:20:00", "2026-06-26 09:31:00"])
        self.assertEqual(row["values"]["bbi"], 11)

    def test_filters_to_0930_when_call_auction_indicator_is_missing(self) -> None:
        client = FakeIfinClient([
            {"thscode": "600519.SH", "time": "2026-06-26 09:20:00", "BBI": "", "close": 100},
            {"thscode": "600519.SH", "time": "2026-06-26 09:31:00", "BBI": 11, "close": 101},
        ])

        row = client.fetch_high_frequency_snapshot("2026-06-26", ["600519"])["results"][0]

        self.assertFalse(row["has_call_auction_values"])
        self.assertEqual(row["display_starttime"], "09:30:00")
        self.assertEqual([point["time"] for point in row["series"]["bbi"]], ["2026-06-26 09:31:00"])
        self.assertEqual(row["values"]["bbi"], 11)

    def test_parses_compact_datetime(self) -> None:
        self.assertEqual(str(parse_trade_time("20260626091500")), "09:15:00")


if __name__ == "__main__":
    unittest.main()
