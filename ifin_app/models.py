from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MoneyFlow:
    trade_date: str
    symbol: str
    name: str
    close: float
    pct_chg: float
    main_net_inflow: float
    super_large_net_inflow: float
    retail_net_inflow: float
    turnover_rate: float
    volume_ratio: float


@dataclass(frozen=True)
class Announcement:
    publish_date: str
    symbol: str
    title: str
    category: str
    sentiment: int
    risk_level: int
    url: str = ""


