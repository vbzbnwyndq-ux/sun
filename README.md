# iFin A-share Buy/Sell Point Analysis

This project is a local web app for daily A-share signal analysis. It combines:

- money flow signals
- announcement catalyst and risk signals
- simple price/volume confirmation
- SQLite persistence
- a browser dashboard

The system is not an investment adviser. It is a data and rule engine that must be calibrated with real iFin responses and backtesting before it can support trading decisions.

## Run

```powershell
python app.py --host 127.0.0.1 --port 8765
```

Open:

```text
http://127.0.0.1:8765
```

## Auto Refresh

After the page is opened, the browser runtime automatically refreshes the high-frequency indicator list, summary cards, and charts during A-share trading sessions.

- Frequency: at most once every 60 seconds.
- Trading sessions: 09:15-11:30 and 13:00-15:00, Beijing time, Monday to Friday.
- Scope: the page reuses the latest stock symbols entered in the filter box and persists them in `localStorage`.
- Guardrail: high-frequency data still requires a bounded stock list; the app does not auto-query the whole market.
- Runtime: the refresh loop runs in `web/app.js`; it does not depend on Codex after the server and browser page are open.

## Local `.env`

Create this file in the project root:

```text
C:\Users\sss59\.codex\worktrees\22fb\iFin\.env
```

Example:

```text
IFIN_DEMO_MODE=0
IFIN_BASE_URL=https://quantapi.51ifind.com
IFIN_REFRESH_TOKEN=your_refresh_token
IFIN_ACCESS_TOKEN=your_optional_access_token
IFIN_MONEY_FLOW_QUERY=主力资金流向
```

`.env` is ignored by Git. Do not send real credentials in chat.

## iFin HTTP Contract

The adapter follows the official QuantAPI HTTP example:

- refresh token endpoint: `POST https://quantapi.51ifind.com/api/v1/get_access_token`
- refresh token header: `refresh_token`
- data request header: `access_token`
- request body: JSON

Current endpoint mapping:

- Money flow: `POST /api/v1/smart_stock_picking`
- Announcements: `POST /api/v1/report_query`

The money-flow query defaults to:

```text
{date} {symbols} 主力资金流向 最新价 涨跌幅 量比 换手率
```

You can tune the query with `IFIN_MONEY_FLOW_QUERY`.

## API

```text
GET /api/health
GET /api/analyze?date=2026-06-26
GET /api/analyze?date=2026-06-26&symbols=600519,300750
POST /api/sync
```

`POST /api/sync` body:

```json
{
  "date": "2026-06-26",
  "symbols": "600519,300750"
}
```

## Important Caveats

The current iFin parser is defensive, not final. It accepts several common response shapes such as `tables`, nested `table`, and `data`, and it maps likely Chinese/English field aliases. You still need to verify the exact JSON returned by your account.

Before treating signals seriously, the following must be tightened:

- exact iFin field names for main inflow, super-large inflow, retail inflow, turnover, volume ratio, latest price, and percentage change
- announcement classification rules for inquiry letters, reductions, pledge, lawsuits, guarantees, earnings forecasts, contracts, buybacks, and dividends
- multi-day money-flow continuity, not only same-day money flow
- position-aware sell rules, including cost, stop-loss, take-profit, and drawdown
- historical backtest by signal type and market regime
