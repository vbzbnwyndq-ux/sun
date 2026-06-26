from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from .models import Announcement, MoneyFlow


SCHEMA = """
CREATE TABLE IF NOT EXISTS money_flow (
  trade_date TEXT NOT NULL,
  symbol TEXT NOT NULL,
  name TEXT NOT NULL,
  close REAL NOT NULL,
  pct_chg REAL NOT NULL,
  main_net_inflow REAL NOT NULL,
  super_large_net_inflow REAL NOT NULL,
  retail_net_inflow REAL NOT NULL,
  turnover_rate REAL NOT NULL,
  volume_ratio REAL NOT NULL,
  PRIMARY KEY (trade_date, symbol)
);

CREATE TABLE IF NOT EXISTS announcements (
  publish_date TEXT NOT NULL,
  symbol TEXT NOT NULL,
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  sentiment INTEGER NOT NULL,
  risk_level INTEGER NOT NULL,
  url TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (publish_date, symbol, title)
);

"""


class Store:
    def __init__(self, db_path: str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init()

    def connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    def init(self) -> None:
        with self.connect() as con:
            con.executescript(SCHEMA)

    def upsert_money_flow(self, rows: Iterable[MoneyFlow]) -> None:
        with self.connect() as con:
            con.executemany(
                """
                INSERT INTO money_flow VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(trade_date, symbol) DO UPDATE SET
                  name=excluded.name,
                  close=excluded.close,
                  pct_chg=excluded.pct_chg,
                  main_net_inflow=excluded.main_net_inflow,
                  super_large_net_inflow=excluded.super_large_net_inflow,
                  retail_net_inflow=excluded.retail_net_inflow,
                  turnover_rate=excluded.turnover_rate,
                  volume_ratio=excluded.volume_ratio
                """,
                [
                    (
                        r.trade_date,
                        r.symbol,
                        r.name,
                        r.close,
                        r.pct_chg,
                        r.main_net_inflow,
                        r.super_large_net_inflow,
                        r.retail_net_inflow,
                        r.turnover_rate,
                        r.volume_ratio,
                    )
                    for r in rows
                ],
            )

    def upsert_announcements(self, rows: Iterable[Announcement]) -> None:
        with self.connect() as con:
            con.executemany(
                """
                INSERT INTO announcements VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(publish_date, symbol, title) DO UPDATE SET
                  category=excluded.category,
                  sentiment=excluded.sentiment,
                  risk_level=excluded.risk_level,
                  url=excluded.url
                """,
                [
                    (
                        r.publish_date,
                        r.symbol,
                        r.title,
                        r.category,
                        r.sentiment,
                        r.risk_level,
                        r.url,
                    )
                    for r in rows
                ],
            )

    def latest_trade_date(self) -> str | None:
        with self.connect() as con:
            row = con.execute("SELECT MAX(trade_date) AS d FROM money_flow").fetchone()
            return row["d"] if row and row["d"] else None

    def get_money_flow(self, trade_date: str, symbols: list[str] | None = None) -> list[MoneyFlow]:
        params: list[str] = [trade_date]
        where = "trade_date = ?"
        if symbols:
            placeholders = ",".join("?" for _ in symbols)
            where += f" AND (symbol IN ({placeholders}) OR name IN ({placeholders}))"
            params.extend(symbols)
            params.extend(symbols)
        with self.connect() as con:
            rows = con.execute(
                f"SELECT * FROM money_flow WHERE {where} ORDER BY main_net_inflow DESC",
                params,
            ).fetchall()
        return [MoneyFlow(**dict(row)) for row in rows]

    def get_announcements(self, trade_date: str, symbols: list[str]) -> dict[str, list[Announcement]]:
        if not symbols:
            return {}
        placeholders = ",".join("?" for _ in symbols)
        with self.connect() as con:
            rows = con.execute(
                f"""
                SELECT * FROM announcements
                WHERE publish_date <= ? AND symbol IN ({placeholders})
                ORDER BY publish_date DESC
                """,
                [trade_date, *symbols],
            ).fetchall()
        grouped: dict[str, list[Announcement]] = {}
        for row in rows:
            item = Announcement(**dict(row))
            grouped.setdefault(item.symbol, []).append(item)
        return grouped
