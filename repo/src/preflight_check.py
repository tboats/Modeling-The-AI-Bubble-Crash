"""
Automated Preflight Telemetry & Anomaly Detector for AI Bubble Crash Monitor Updates.
Pulls live Yahoo Finance cohort pricing, flags >= 3.0% single-day relative divergences vs. S&P 500,
fetches latest official BLS Nonfarm Payrolls, and generates mandatory Signpost 1-4 search sweeps.
"""

from datetime import datetime
import json
import sys
from typing import Any, Dict, List, Optional
import urllib.request


MONITORED_TICKERS: List[Dict[str, str]] = [
    {"symbol": "^GSPC", "cohort": "Benchmark", "name": "S&P 500 Index"},
    {"symbol": "^IXIC", "cohort": "Benchmark", "name": "Nasdaq Composite"},
    {"symbol": "CRWV", "cohort": "Neocloud", "name": "CoreWeave"},
    {"symbol": "NBIS", "cohort": "Neocloud", "name": "Nebius Group"},
    {"symbol": "APLD", "cohort": "Neocloud", "name": "Applied Digital"},
    {"symbol": "NVDA", "cohort": "Silicon", "name": "Nvidia"},
    {"symbol": "AMD", "cohort": "Silicon", "name": "AMD"},
    {"symbol": "MU", "cohort": "Silicon", "name": "Micron"},
    {"symbol": "TSM", "cohort": "Silicon", "name": "TSMC"},
    {"symbol": "AVGO", "cohort": "Silicon", "name": "Broadcom"},
    {"symbol": "VRT", "cohort": "Infra/Cooling", "name": "Vertiv"},
    {"symbol": "ANET", "cohort": "Networking", "name": "Arista Networks"},
    {"symbol": "ORCL", "cohort": "Hyperscaler/Cloud", "name": "Oracle"},
    {"symbol": "GOOGL", "cohort": "Hyperscaler", "name": "Alphabet"},
    {"symbol": "META", "cohort": "Hyperscaler", "name": "Meta Platforms"},
    {"symbol": "MSFT", "cohort": "Hyperscaler", "name": "Microsoft"},
    {"symbol": "AMZN", "cohort": "Hyperscaler", "name": "Amazon"},
]

TIER2_BUILDERS = [
    "Nscale",
    "CoreWeave",
    "Crusoe",
    "Lambda",
    "Nebius",
    "Applied Digital",
    "QTS",
    "Vantage",
]

UPSTREAM_CHOKEPOINTS = [
    "TSMC CoWoS",
    "SK Hynix HBM4",
    "Micron HBM",
    "Vertiv",
    "Eaton",
    "Vera Rubin",
]


def compute_equity_metrics(
    symbol: str,
    timestamps: List[int],
    highs: List[Optional[float]],
    lows: List[Optional[float]],
    closes: List[Optional[float]],
) -> Dict[str, Any]:
    """Compute last close, 1-day return, 6M peak, and post-peak low from OHLC series."""
    valid = [
        (t, float(h), float(l), float(c))
        for t, h, l, c in zip(timestamps, highs, lows, closes)
        if h is not None and l is not None and c is not None
    ]
    if len(valid) < 2:
        raise ValueError(f"Insufficient valid bars for {symbol}")

    last_t, _, _, last_close = valid[-1]
    _, _, _, prev_close = valid[-2]
    peak_t, peak_high, _, _ = max(valid, key=lambda row: row[1])
    post_peak = [row for row in valid if row[0] >= peak_t]
    low_t, _, post_peak_low, _ = min(post_peak, key=lambda row: row[2])

    return {
        "symbol": symbol,
        "last_date": datetime.fromtimestamp(last_t).strftime("%Y-%m-%d"),
        "last_close": round(last_close, 2),
        "day_return_pct": round(((last_close / prev_close) - 1.0) * 100.0, 2),
        "peak_date": datetime.fromtimestamp(peak_t).strftime("%Y-%m-%d"),
        "peak_high": round(peak_high, 2),
        "drawdown_from_peak_pct": round(((last_close / peak_high) - 1.0) * 100.0, 1),
        "post_peak_low_date": datetime.fromtimestamp(low_t).strftime("%Y-%m-%d"),
        "post_peak_low": round(post_peak_low, 2),
        "max_drawdown_pct": round(((post_peak_low / peak_high) - 1.0) * 100.0, 1),
    }


def find_relative_divergences(
    metrics: List[Dict[str, Any]],
    benchmark_symbol: str = "^GSPC",
    threshold_pct: float = 3.0,
) -> List[Dict[str, Any]]:
    """Flag stocks whose single-day return diverges from the benchmark by >= threshold_pct."""
    bench_row = next((m for m in metrics if m["symbol"] == benchmark_symbol), None)
    if bench_row is None:
        return []
    bench_ret = float(bench_row["day_return_pct"])
    flagged: List[Dict[str, Any]] = []
    for row in metrics:
        if row["symbol"] in (benchmark_symbol, "^IXIC"):
            continue
        rel_move = round(float(row["day_return_pct"]) - bench_ret, 2)
        if abs(rel_move) >= threshold_pct:
            flagged.append(
                {
                    "symbol": row["symbol"],
                    "day_return_pct": row["day_return_pct"],
                    "relative_vs_spx_pct": rel_move,
                    "direction": "negative" if rel_move < 0 else "positive",
                }
            )
    flagged.sort(key=lambda item: abs(item["relative_vs_spx_pct"]), reverse=True)
    return flagged


def compute_payrolls_summary(bls_rows_desc: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Compute chronological MoM payroll changes (thousands) and 3M rolling average."""
    chron = list(reversed(bls_rows_desc))
    out: List[Dict[str, Any]] = []
    changes: List[float] = []
    for idx in range(1, len(chron)):
        cur = chron[idx]
        prev = chron[idx - 1]
        mom = round(float(cur["value"]) - float(prev["value"]), 1)
        changes.append(mom)
        rolling = round(sum(changes[-3:]) / 3.0, 1) if len(changes) >= 3 else None
        out.append(
            {
                "year": cur["year"],
                "period_name": cur["periodName"],
                "level_k": float(cur["value"]),
                "mom_change_k": int(round(mom)),
                "rolling_3m_k": rolling,
            }
        )
    return out


def build_required_search_queries(
    as_of_date: str,
    divergences: List[Dict[str, Any]],
) -> List[Dict[str, str]]:
    """Generate mandatory Signpost 1-4 web search queries plus dynamic outlier checks."""
    dt = datetime.strptime(as_of_date, "%Y-%m-%d")
    month_year = dt.strftime("%B %Y")
    queries = [
        {
            "signpost": "1 (Physical Builds & Tier-2 Neoclouds)",
            "query": f"({' OR '.join(TIER2_BUILDERS[:6])}) ('paused' OR 'halted' OR 'ramp-down' OR 'delayed' OR 'canceled' OR 'financing') 'data center' {month_year}",
        },
        {
            "signpost": "1 (AI Lab Cash Burn & Hyperscaler CapEx)",
            "query": f"(OpenAI OR Anthropic OR Microsoft OR Alphabet OR Amazon OR Meta OR Oracle) capex OR ARR OR data center backlog {month_year}",
        },
        {
            "signpost": "2 (Upstream Silicon & Power Chokepoints)",
            "query": f"({' OR '.join(UPSTREAM_CHOKEPOINTS[:4])}) ('deferred' OR 'cut' OR 'pushed out' OR 'CoWoS' OR 'HBM4' OR 'Vera Rubin' OR '10-Q') {month_year}",
        },
        {
            "signpost": "3 (Credit Spreads, CDS & Bank Warehouses)",
            "query": f"(CoreWeave OR Oracle OR Nvidia OR Nscale) ('5-year CDS' OR 'basis points' OR 'bond yield' OR 'warehouse' OR 'guarantee') {month_year}",
        },
        {
            "signpost": "4 (Macro, Fed Policy & Market Benchmarks)",
            "query": f"S&P 500 Nasdaq FOMC PCE nonfarm payrolls {dt.strftime('%B %d %Y')}",
        },
    ]
    for div in divergences:
        sym = div["symbol"]
        queries.append(
            {
                "signpost": f"Divergence Alert ({sym} {div['relative_vs_spx_pct']:+.2f}% vs SPX)",
                "query": f"{sym} stock news data center AI OR guidance {dt.strftime('%B %Y')}",
            }
        )
    return queries


def fetch_yahoo_equity_snapshot(range_str: str = "6mo") -> List[Dict[str, Any]]:
    """Fetch OHLC history from Yahoo Finance chart endpoint for all monitored tickers."""
    results: List[Dict[str, Any]] = []
    for item in MONITORED_TICKERS:
        sym = item["symbol"]
        encoded = sym.replace("^", "%5E")
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?interval=1d&range={range_str}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        chart_res = payload["chart"]["result"][0]
        quote = chart_res["indicators"]["quote"][0]
        metrics = compute_equity_metrics(
            symbol=sym,
            timestamps=chart_res["timestamp"],
            highs=quote["high"],
            lows=quote["low"],
            closes=quote["close"],
        )
        metrics["cohort"] = item["cohort"]
        metrics["name"] = item["name"]
        results.append(metrics)
    return results


def fetch_bls_payrolls(start_year: int = 2025, end_year: int = 2026) -> List[Dict[str, Any]]:
    """Fetch official seasonally adjusted Nonfarm Payrolls (CES0000000001) from BLS API v2."""
    url = "https://api.bls.gov/publicAPI/v2/timeseries/data/CES0000000001"
    body = json.dumps(
        {"seriesid": ["CES0000000001"], "startyear": str(start_year), "endyear": str(end_year)}
    ).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    series = payload["Results"]["series"][0]["data"]
    return compute_payrolls_summary(series)


def run_preflight(as_json: bool = False) -> Dict[str, Any]:
    """Execute full telemetry pull, divergence scan, BLS check, and query generation."""
    equities = fetch_yahoo_equity_snapshot()
    divergences = find_relative_divergences(equities)
    latest_date = equities[0]["last_date"]
    try:
        payrolls = fetch_bls_payrolls()[-6:]
    except Exception as exc:
        payrolls = [{"error": str(exc)}]

    queries = build_required_search_queries(latest_date, divergences)
    report = {
        "snapshot_date": latest_date,
        "equities": equities,
        "relative_divergences_ge_3pct": divergences,
        "recent_bls_payrolls": payrolls,
        "mandatory_search_queries": queries,
    }

    if as_json:
        print(json.dumps(report, indent=2))
        return report

    print(f"\n=== AI BUBBLE MONITOR PREFLIGHT ({latest_date}) ===")
    print("\n--- 1. Equity Cohort Snapshot (6M Cycle Peak Reference) ---")
    for row in equities:
        print(
            f"  {row['symbol']:<6} ({row['cohort']:<17}) | Close: {row['last_close']:>8.2f} "
            f"| 1D: {row['day_return_pct']:>+6.2f}% | Off Peak ({row['peak_date']}): {row['drawdown_from_peak_pct']:>+6.1f}% "
            f"| Max DD: {row['max_drawdown_pct']:>+6.1f}%"
        )

    print("\n--- 2. Single-Day Relative Divergence Alerts (>= 3.0% vs. ^GSPC) ---")
    if not divergences:
        print("  None flagged today.")
    else:
        for div in divergences:
            print(
                f"  [ALERT] {div['symbol']:<6}: 1D={div['day_return_pct']:>+6.2f}% "
                f"(Rel vs SPX: {div['relative_vs_spx_pct']:>+6.2f}%)"
            )

    print("\n--- 3. Latest BLS Nonfarm Payrolls (CES0000000001) ---")
    for p in payrolls:
        if "error" in p:
            print(f"  Error fetching BLS: {p['error']}")
        else:
            print(
                f"  {p['year']}-{p['period_name']:<9}: {p['mom_change_k']:>+5d}k "
                f"(3M Avg: {p['rolling_3m_k']})"
            )

    print("\n--- 4. Mandatory Signpost Search Sweep ---")
    for q in queries:
        print(f"  [{q['signpost']}]\n    {q['query']}")

    return report


if __name__ == "__main__":
    run_preflight(as_json="--json" in sys.argv[1:])
