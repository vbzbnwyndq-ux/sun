from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from datetime import time as dt_time
from typing import Any

from .config import Settings
from .models import Announcement, MoneyFlow


HIGH_FREQUENCY_FIELDS = [
    ("stock", "\u80a1\u7968", None),
    ("price_change", "\u6700\u65b0\u4ef7/\u6da8\u8dcc\u5e45", None),
    ("turnover_rate", "\u6362\u624b\u7387", "turnoverRatio"),
    ("sell_volume", "\u5185\u76d8", "sellVolume"),
    ("buy_volume", "\u5916\u76d8", "buyVolume"),
    ("bbi", "BBI\u591a\u7a7a\u6307\u6570", "BBI"),
    ("ddi", "DDI\u65b9\u5411\u6807\u51c6\u79bb\u5dee\u6307\u6570", "DDI"),
    ("dma", "DMA\u5e73\u5747\u7ebf\u5dee", "DMA"),
    ("ma", "MA\u7b80\u5355\u79fb\u52a8\u5e73\u5747", "MA"),
    ("expma", "EXPMA\u6307\u6570\u5e73\u5747\u6570", "EXPMA"),
    ("macd", "MACD\u6307\u6570\u5e73\u6ed1\u5f02\u540c\u5e73\u5747", "MACD"),
    ("mtm", "MTM\u52a8\u529b\u6307\u6807", "MTM"),
    ("priceosc", "PRICEOSC\u4ef7\u683c\u632f\u8361\u6307\u6807", "PRICEOSC"),
    ("trix", "TRIX\u4e09\u91cd\u6307\u6570\u5e73\u6ed1\u5e73\u5747", "TRIX"),
    ("bias", "BIAS\u4e56\u79bb\u7387", "BIAS"),
    ("cci", "CCI\u987a\u52bf\u6307\u6807", "CCI"),
    ("dbcd", "DBCD\u5f02\u540c\u79bb\u5dee\u4e56\u79bb\u7387", "DBCD"),
    ("dpo", "DPO\u533a\u95f4\u9707\u8361\u7ebf", "DPO"),
    ("kdj", "KDJ\u968f\u673a\u6307\u6807", "KDJ"),
    ("lwr", "LWR\u5a01\u5ec9\u6307\u6807", "LWR"),
    ("roc", "ROC\u53d8\u52a8\u901f\u7387", "ROC"),
    ("rsi", "RSI\u76f8\u5bf9\u5f3a\u5f31\u6307\u6807", "RSI"),
    ("si", "SI\u6446\u52a8\u6307\u6807", "SI"),
    ("srdm", "SRDM\u52a8\u5411\u901f\u5ea6\u6bd4\u7387", "SRDM"),
    ("vroc", "VROC\u91cf\u53d8\u52a8\u901f\u7387", "VROC"),
    ("vrsi", "VRSI\u91cf\u76f8\u5bf9\u5f3a\u5f31", "VRSI"),
    ("wr", "WR\u5a01\u5ec9\u6307\u6807", "WR"),
    ("arbr", "ARBR\u4eba\u6c14\u610f\u613f\u6307\u6807", "ARBR"),
    ("cr", "CR\u80fd\u91cf\u6307\u6807", "CR"),
    ("psy", "PSY\u5fc3\u7406\u6307\u6807", "PSY"),
    ("vr", "VR\u6210\u4ea4\u91cf\u6bd4\u7387", "VR"),
    ("wad", "WAD\u5a01\u5ec9\u805a\u6563\u6307\u6807", "WAD"),
    ("mfi", "MFl\u8d44\u91d1\u6d41\u5411\u6307\u6807", "MFI"),
    ("obv", "OBV\u80fd\u91cf\u6f6e", "OBV"),
    ("pvt", "PVT\u91cf\u4ef7\u8d8b\u52bf\u6307\u6807", "PVT"),
    ("wvad", "WVAD\u5a01\u5ec9\u53d8\u5f02\u79bb\u6563\u91cf", "WVAD"),
    ("bbiboll", "BBIBOLL\u591a\u7a7a\u5e03\u6797\u7ebf", "BBIBOLL"),
    ("boll", "BOLL\u5e03\u6797\u7ebf", "BOLL"),
    ("cdp", "CDP\u9006\u52bf\u64cd\u4f5c", "CDP"),
    ("env", "ENV\u6307\u6807", "ENV"),
    ("mike", "MIKE\u9ea6\u514b\u6307\u6807", "MIKE"),
    ("volume_ratio", "\u91cf\u6bd4", "LB"),
    ("vma", "VMA\u91cf\u7b80\u5355\u79fb\u52a8\u5e73\u5747", "VMA"),
    ("vmacd", "VMACD\u91cf\u6307\u6570\u5e73\u6ed1\u5f02\u540c\u5e73\u5747", "VMACD"),
    ("vosc", "VOSC\u6210\u4ea4\u91cf\u9707\u8361", "VOSC"),
    ("tapi", "TAPI\u52a0\u6748\u6307\u6570\u6210\u4ea4\u503c", "TAPI"),
    ("vstd", "VSTD\u6210\u4ea4\u91cf\u6807\u51c6\u5dee", "VSTD"),
    ("adtm", "ADTM\u52a8\u6001\u4e70\u5356\u6c14\u6307\u6807", "ADTM"),
    ("mi", "MI\u52a8\u91cf\u6307\u6807", "MI"),
    ("micd", "MICD\u5f02\u540c\u79bb\u5dee\u52a8\u529b\u6307\u6570", "MICD"),
    ("rc", "RC\u53d8\u5316\u7387\u6307\u6570", "RC"),
    ("rccd", "RCCD\u5f02\u540c\u79bb\u5dee\u53d8\u5316\u7387\u6307\u6570", "RCCD"),
    ("srmi", "SRMI\uff08MI\u4fee\u6b63\u6307\u6807\uff09", "SRMI"),
    ("dptb", "DPTB\u5927\u76d8\u540c\u6b65\u6307\u6807", "DPTB"),
    ("jdqs", "JDQS\u9636\u6bb5\u5f3a\u52bf\u6307\u6807", "JDQS"),
    ("jdrs", "JDRS\u9636\u6bb5\u5f31\u52bf\u6307\u6807", "JDRS"),
    ("zdzb", "ZDZB\u7b51\u5e95\u6307\u6807", "ZDZB"),
    ("atr", "ATR\u771f\u5b9e\u6ce2\u5e45", "ATR"),
    ("mass", "MASS\u6885\u4e1d\u7ebf", "MASS"),
    ("std", "STD\u6807\u51c6\u5dee", "STD"),
    ("vhf", "VHF\u7eb5\u6a2a\u6307\u6807", "VHF"),
    ("cvlt", "CVLT\u4f73\u5e86\u79bb\u6563\u6307\u6807", "CVLT"),
    ("change_ratio_accumulated", "\u7d2f\u8ba1\u6da8\u8dcc\u5e45\uff08\u4ec5\u652f\u6301\u5f53\u65e5\uff09", "changeRatio_accumulated"),
]

CALL_AUCTION_START = dt_time(9, 15)
CONTINUOUS_AUCTION_START = dt_time(9, 30)
HIGH_FREQUENCY_TIME_KEYS = (
    "time",
    "datetime",
    "dateTime",
    "date_time",
    "tradeTime",
    "trade_time",
    "hqTime",
    "hq_time",
    "updateTime",
    "ticktime",
    "\u65f6\u95f4",
    "\u65e5\u671f",
)


class IfinClient:
    """HTTP adapter for live iFin QuantAPI data only."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._access_token = settings.access_token

    def validate_live_config(self) -> None:
        if not self._access_token and not self.settings.refresh_token:
            raise RuntimeError("\u7f3a\u5c11 IFIN_ACCESS_TOKEN \u6216 IFIN_REFRESH_TOKEN\uff0c\u7cfb\u7edf\u5df2\u7981\u6b62 Demo \u6570\u636e")

    def fetch_money_flow(self, trade_date: str | None = None, symbols: list[str] | None = None) -> list[MoneyFlow]:
        self.validate_live_config()
        target_date = trade_date or date.today().isoformat()
        terms = normalize_terms(symbols)
        payload = self._post_json(
            "/api/v1/smart_stock_picking",
            {
                "searchstring": self._money_flow_query(target_date, terms),
                "searchtype": "stock",
            },
        )
        rows = [self._map_money_flow(item, target_date) for item in self._extract_records(payload)]
        rows = [row for row in rows if row.symbol]
        code_terms = {normalize_symbol(item) for item in terms if normalize_symbol(item)}
        if code_terms:
            rows = [row for row in rows if normalize_symbol(row.symbol) in code_terms]
        return rows

    def fetch_announcements(self, trade_date: str | None = None, symbols: list[str] | None = None) -> list[Announcement]:
        self.validate_live_config()
        target_date = trade_date or date.today().isoformat()
        code_terms = [normalize_symbol(item) for item in normalize_terms(symbols) if normalize_symbol(item)]
        if not code_terms:
            return []
        begin_date = (datetime.strptime(target_date, "%Y-%m-%d") - timedelta(days=10)).strftime("%Y-%m-%d")
        payload = self._post_json(
            "/api/v1/report_query",
            {
                "codes": ",".join(to_ths_code(item) for item in code_terms),
                "functionpara": {"reportType": "901"},
                "beginrDate": begin_date,
                "endrDate": target_date,
                "outputpara": "reportDate:Y,thscode:Y,secName:Y,ctime:Y,reportTitle:Y,pdfURL:Y,seq:Y",
            },
        )
        return [self._map_announcement(item) for item in self._extract_records(payload)]

    def fetch_high_frequency_snapshot(self, trade_date: str | None, symbols: list[str] | None) -> dict:
        self.validate_live_config()
        target_date = trade_date or date.today().isoformat()
        terms = normalize_terms(symbols)
        stocks = self._resolve_stocks(terms)
        if not stocks:
            return {"trade_date": target_date, "fields": self.high_frequency_fields(), "results": []}

        indicators = ["close", "changeRatio", *[field[2] for field in HIGH_FREQUENCY_FIELDS if field[2]]]
        indicator_text = ",".join(dict.fromkeys(indicators))
        starttime = f"{target_date} 09:15:00"
        endtime = f"{target_date} 15:15:00"
        codes = ",".join(stock["ths_code"] for stock in stocks)
        payload = self._post_json(
            "/api/v1/high_frequency",
            {
                "codes": codes,
                "indicators": indicator_text,
                "starttime": starttime,
                "endtime": endtime,
            },
        )
        records = self._extract_records(payload)
        returned_keys = {str(key) for record in records for key in record.keys()}
        by_code = {normalize_symbol(stock["symbol"]): stock for stock in stocks}
        for record in records:
            code = normalize_symbol(first_value(record, ("thscode", "code", "symbol", "\u8bc1\u5238\u4ee3\u7801")))
            if not code:
                continue
            stock = by_code.setdefault(code, {"symbol": code, "name": code, "ths_code": to_ths_code(code)})
            stock.setdefault("_records", []).append(record)

        results = []
        for stock in by_code.values():
            stock_records = stock.get("_records", [])
            has_call_auction_values = has_indicator_values_between(
                stock_records,
                HIGH_FREQUENCY_FIELDS,
                CALL_AUCTION_START,
                CONTINUOUS_AUCTION_START,
            )
            display_records = stock_records if has_call_auction_values else records_from_time(stock_records, CONTINUOUS_AUCTION_START)
            change_ratio_series = series_values(display_records, ("changeRatio", "changeratio", "CHANGERATIO", "\u6da8\u8dcc\u5e45"))
            accumulated_change_ratio = latest_value(
                display_records,
                ("changeRatio_accumulated", "changeratio_accumulated", "CHANGERATIO_ACCUMULATED"),
            )
            row = {
                "symbol": stock["symbol"],
                "name": stock["name"],
                "close": latest_value(display_records, ("close", "\u6536\u76d8\u4ef7", "\u6700\u65b0\u4ef7")),
                "pct_chg": first_not_none(
                    accumulated_change_ratio,
                    sum_series(change_ratio_series),
                    latest_value(display_records, ("changeRatio", "\u6da8\u8dcc\u5e45")),
                ),
                "values": {},
                "series": {},
                "display_starttime": "09:15:00" if has_call_auction_values else "09:30:00",
                "has_call_auction_values": has_call_auction_values,
            }
            for key, _label, indicator in HIGH_FREQUENCY_FIELDS:
                if indicator:
                    aliases = (indicator, indicator.lower(), indicator.upper())
                    row["series"][key] = series_values(display_records, aliases)
                    if key in {"turnover_rate", "sell_volume", "buy_volume"}:
                        row["values"][key] = sum_series(row["series"][key])
                    else:
                        row["values"][key] = latest_value(display_records, aliases)
            results.append(row)
        unavailable = [
            {"key": key, "label": label, "indicator": indicator}
            for key, label, indicator in HIGH_FREQUENCY_FIELDS
            if indicator and not indicator_returned(indicator, returned_keys)
        ]
        return {
            "trade_date": target_date,
            "fields": self.high_frequency_fields(),
            "results": results,
            "unavailable_fields": unavailable,
            "returned_indicators": sorted(returned_keys),
            "query_context": {
                "endpoint": "/api/v1/high_frequency",
                "codes": codes,
                "indicators": indicator_text,
                "starttime": starttime,
                "endtime": endtime,
            },
        }

    @staticmethod
    def high_frequency_fields() -> list[dict]:
        return [
            {"key": key, "label": label, "indicator": indicator}
            for key, label, indicator in HIGH_FREQUENCY_FIELDS
        ]

    def _resolve_stocks(self, terms: list[str]) -> list[dict]:
        if not terms:
            raise RuntimeError("\u8bf7\u8f93\u5165\u80a1\u7968\u4ee3\u7801\u6216\u540d\u79f0\uff1b\u9ad8\u9891\u5e8f\u5217\u4e0d\u652f\u6301\u672a\u9650\u5b9a\u5168\u5e02\u573a\u62c9\u53d6")
        stocks: list[dict] = []
        seen: set[str] = set()
        for term in terms:
            code = normalize_symbol(term)
            if code:
                try:
                    item = self._resolve_stock_name(term)
                except RuntimeError:
                    symbol = code
                    item = {"symbol": symbol, "name": symbol, "ths_code": to_ths_code(symbol)}
            else:
                item = self._resolve_stock_name(term)
            if item["symbol"] not in seen:
                seen.add(item["symbol"])
                stocks.append(item)
        return stocks

    def _resolve_stock_name(self, term: str) -> dict:
        payload = self._post_json(
            "/api/v1/smart_stock_picking",
            {"searchstring": term, "searchtype": "stock"},
        )
        for record in self._extract_records(payload):
            symbol = normalize_symbol(first_value(record, MONEY_SYMBOL_KEYS))
            if not symbol:
                continue
            return {
                "symbol": symbol,
                "name": str(first_value(record, MONEY_NAME_KEYS) or term),
                "ths_code": to_ths_code(symbol),
            }
        raise RuntimeError(f"\u672a\u627e\u5230\u80a1\u7968\uff1a{term}")

    def _post_json(self, path: str, body: dict) -> dict:
        token = self._ensure_access_token()
        return self._request_json(path, body, {"access_token": token})

    def _ensure_access_token(self) -> str:
        if self._access_token:
            return self._access_token
        if not self.settings.refresh_token:
            raise RuntimeError("\u7f3a\u5c11 IFIN_REFRESH_TOKEN\uff0c\u65e0\u6cd5\u5237\u65b0 iFin Access Token")
        payload = self._request_json(
            "/api/v1/get_access_token",
            {},
            {"refresh_token": self.settings.refresh_token},
        )
        token = str(payload.get("data", {}).get("access_token") or "")
        if not token:
            raise RuntimeError(f"iFin access_token missing in response: {payload}")
        self._access_token = token
        return token

    def _request_json(self, path: str, body: dict, extra_headers: dict[str, str]) -> dict:
        req = urllib.request.Request(
            self.settings.base_url.rstrip("/") + path,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", **extra_headers},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"iFin HTTP {exc.code}: {exc.read().decode('utf-8', errors='ignore')}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"iFin network error: {exc.reason}") from exc

        error_code = payload.get("errorcode") or payload.get("errorCode") or payload.get("code")
        if error_code not in (None, 0, "0", "success", "SUCCESS"):
            raise RuntimeError(f"iFin API error {error_code}: {payload}")
        return payload

    def _money_flow_query(self, trade_date: str, terms: list[str]) -> str:
        dt = datetime.strptime(trade_date, "%Y-%m-%d")
        date_text = f"{dt.year}\u5e74{dt.month}\u6708{dt.day}\u65e5"
        term_text = " ".join(terms)
        return " ".join(
            part
            for part in [
                date_text,
                term_text,
                self.settings.money_flow_query,
                "\u6700\u65b0\u4ef7 \u6da8\u8dcc\u5e45 \u91cf\u6bd4 \u6362\u624b\u7387",
            ]
            if part
        )

    def _map_money_flow(self, item: dict, fallback_date: str) -> MoneyFlow:
        symbol = normalize_symbol(first_value(item, MONEY_SYMBOL_KEYS))
        return MoneyFlow(
            trade_date=str(first_value(item, ("trade_date", "tradeDate", "\u65e5\u671f", "\u65f6\u95f4")) or fallback_date),
            symbol=symbol,
            name=str(first_value(item, MONEY_NAME_KEYS) or symbol),
            close=to_float(first_value(item, ("close", "latest", "\u6700\u65b0\u4ef7", "\u6536\u76d8\u4ef7", "\u73b0\u4ef7"))),
            pct_chg=to_float(first_value(item, ("pct_chg", "pctChg", "changeRatio", "\u6da8\u8dcc\u5e45", "\u6da8\u5e45"))),
            main_net_inflow=to_float(first_value(item, ("main_net_inflow", "mainNetInflow", "\u4e3b\u529b\u51c0\u6d41\u5165", "\u4e3b\u529b\u51c0\u989d", "\u4e3b\u529b\u8d44\u91d1\u51c0\u6d41\u5165"))),
            super_large_net_inflow=to_float(first_value(item, ("super_large_net_inflow", "superLargeNetInflow", "\u8d85\u5927\u5355\u51c0\u6d41\u5165", "\u8d85\u5927\u5355\u51c0\u989d"))),
            retail_net_inflow=to_float(first_value(item, ("retail_net_inflow", "retailNetInflow", "\u6563\u6237\u51c0\u6d41\u5165", "\u6563\u6237\u8d44\u91d1\u51c0\u6d41\u5165"))),
            turnover_rate=to_float(first_value(item, ("turnover_rate", "turnoverRate", "\u6362\u624b\u7387"))),
            volume_ratio=to_float(first_value(item, ("volume_ratio", "volumeRatio", "\u91cf\u6bd4"))),
        )

    def _map_announcement(self, item: dict) -> Announcement:
        title = str(first_value(item, ("title", "reportTitle", "\u516c\u544a\u6807\u9898", "\u6807\u9898")) or "")
        category, sentiment, risk_level = classify_announcement(title)
        return Announcement(
            publish_date=str(first_value(item, ("publish_date", "publishDate", "reportDate", "ctime", "\u516c\u544a\u65e5\u671f")) or ""),
            symbol=normalize_symbol(first_value(item, ("symbol", "code", "thscode", "\u8bc1\u5238\u4ee3\u7801"))),
            title=title,
            category=str(first_value(item, ("category", "type", "\u516c\u544a\u7c7b\u578b")) or category),
            sentiment=int(first_value(item, ("sentiment", "\u60c5\u7eea")) or sentiment),
            risk_level=int(first_value(item, ("risk_level", "riskLevel", "\u98ce\u9669\u7b49\u7ea7")) or risk_level),
            url=str(first_value(item, ("url", "pdfURL", "\u516c\u544a\u94fe\u63a5")) or ""),
        )

    @staticmethod
    def _extract_records(payload: dict) -> list[dict]:
        if isinstance(payload.get("data"), list):
            return [item for item in payload["data"] if isinstance(item, dict)]
        if isinstance(payload.get("tables"), list):
            records: list[dict] = []
            for table in payload["tables"]:
                if not isinstance(table, dict):
                    continue
                table_data = table.get("table")
                if isinstance(table_data, dict):
                    base = {key: value for key, value in table.items() if key != "table"}
                    records.extend(explode_column_table({**base, **table_data}))
                else:
                    records.extend(explode_column_table(table))
            return records
        if isinstance(payload.get("data"), dict):
            return explode_column_table(payload["data"])
        return []


MONEY_SYMBOL_KEYS = ("symbol", "code", "thscode", "\u80a1\u7968\u4ee3\u7801", "\u8bc1\u5238\u4ee3\u7801")
MONEY_NAME_KEYS = ("name", "secName", "\u80a1\u7968\u7b80\u79f0", "\u8bc1\u5238\u7b80\u79f0", "\u540d\u79f0")


def normalize_terms(values: list[str] | None) -> list[str]:
    return [str(value).strip() for value in values or [] if str(value).strip()]


def explode_column_table(item: dict[str, Any]) -> list[dict]:
    list_lengths = [len(value) for value in item.values() if isinstance(value, list)]
    if not list_lengths:
        return [item]
    row_count = max(list_lengths)
    rows = []
    for idx in range(row_count):
        row = {}
        for key, value in item.items():
            row[key] = value[idx] if isinstance(value, list) and idx < len(value) else value
        rows.append(row)
    return rows


def first_value(item: dict, keys: tuple[str, ...]) -> Any:
    for key in keys:
        if key in item and item[key] not in (None, ""):
            return item[key]
    for key, value in item.items():
        key_text = str(key).lower()
        if any(alias.lower() in key_text for alias in keys) and value not in (None, ""):
            return value
    return None


def latest_value(records: list[dict], keys: tuple[str, ...]) -> Any:
    for record in reversed(records):
        value = first_value(record, keys)
        if isinstance(value, list):
            for item in reversed(value):
                if item not in (None, ""):
                    return item
        elif value not in (None, ""):
            return value
    return None


def series_values(records: list[dict], keys: tuple[str, ...]) -> list[dict]:
    points = []
    for record in records:
        value = first_value(record, keys)
        if value in (None, "") or isinstance(value, list):
            continue
        points.append({
            "time": str(first_value(record, HIGH_FREQUENCY_TIME_KEYS) or ""),
            "value": value,
        })
    return points


def records_from_time(records: list[dict], start: dt_time) -> list[dict]:
    if not any(record_trade_time(record) is not None for record in records):
        return records
    kept = []
    for record in records:
        record_time = record_trade_time(record)
        if record_time is not None and record_time >= start:
            kept.append(record)
    return kept


def has_indicator_values_between(
    records: list[dict],
    fields: list[tuple[str, str, str | None]],
    start: dt_time,
    end: dt_time,
) -> bool:
    aliases = [
        (indicator, indicator.lower(), indicator.upper())
        for _key, _label, indicator in fields
        if indicator
    ]
    for record in records:
        record_time = record_trade_time(record)
        if record_time is None or record_time < start or record_time >= end:
            continue
        for alias_group in aliases:
            value = first_value(record, alias_group)
            if value not in (None, ""):
                return True
    return False


def record_trade_time(record: dict) -> dt_time | None:
    value = first_value(record, HIGH_FREQUENCY_TIME_KEYS)
    if value in (None, ""):
        return None
    return parse_trade_time(value)


def parse_trade_time(value: Any) -> dt_time | None:
    text = str(value).strip()
    if not text:
        return None
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
        "%Y%m%d %H:%M:%S",
        "%Y%m%d%H%M%S",
        "%H:%M:%S",
        "%H:%M",
    ):
        try:
            return datetime.strptime(text, fmt).time()
        except ValueError:
            pass
    match = re.search(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", text)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2))
    second = int(match.group(3) or 0)
    if hour > 23 or minute > 59 or second > 59:
        return None
    return dt_time(hour, minute, second)


def sum_series(points: list[dict]) -> float | None:
    values = [parse_float(point.get("value")) for point in points]
    numeric_values = [value for value in values if value is not None]
    if not numeric_values:
        return None
    return sum(numeric_values)


def first_not_none(*values: Any) -> Any:
    for value in values:
        if value is not None:
            return value
    return None


def indicator_returned(indicator: str, returned_keys: set[str]) -> bool:
    wanted = {indicator, indicator.lower(), indicator.upper()}
    return any(key in returned_keys for key in wanted)


def to_float(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    parsed = parse_float(value)
    return parsed if parsed is not None else 0.0


def parse_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    text = str(value).replace(",", "").replace("%", "")
    text = text.replace("\u4e07", "e4").replace("\u4ebf", "e8")
    try:
        return float(text)
    except ValueError:
        return None


def normalize_symbol(value: Any) -> str:
    text = str(value or "").strip().upper()
    if "." in text:
        text = text.split(".", 1)[0]
    return "".join(ch for ch in text if ch.isdigit())


def to_ths_code(symbol: str) -> str:
    code = normalize_symbol(symbol)
    if code.startswith(("6", "9")):
        return f"{code}.SH"
    return f"{code}.SZ"


def classify_announcement(title: str) -> tuple[str, int, int]:
    if any(word in title for word in ("\u95ee\u8be2\u51fd", "\u76d1\u7ba1", "\u7acb\u6848", "\u5904\u7f5a", "\u8bc9\u8bbc", "\u51bb\u7ed3")):
        return "\u76d1\u7ba1\u98ce\u9669", -2, 3
    if any(word in title for word in ("\u51cf\u6301", "\u8d28\u62bc", "\u62c5\u4fdd", "\u4e8f\u635f", "\u7ec8\u6b62")):
        return "\u7ecf\u8425\u98ce\u9669", -1, 2
    if any(word in title for word in ("\u4e1a\u7ee9\u9884\u589e", "\u5927\u5e45\u589e\u957f", "\u4e2d\u6807", "\u5408\u540c", "\u56de\u8d2d", "\u5206\u7ea2")):
        return "\u6b63\u5411\u50ac\u5316", 2, 0
    return "\u516c\u544a", 0, 0
