"""
Unit tests for preflight_check telemetry, relative divergence detector, and BLS helpers.
"""

from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from preflight_check import (
    build_required_search_queries,
    compute_equity_metrics,
    compute_payrolls_summary,
    find_relative_divergences,
)


def test_compute_equity_metrics_calculates_post_peak_low_correctly():
    timestamps = [1780000000 + i * 86400 for i in range(4)]
    highs = [100.0, 120.0, 95.0, 92.0]  # Peak is at index 1!
    lows = [70.0, 90.0, 80.0, 85.0]  # 70 is pre-peak, 80 is post-peak low!
    closes = [95.0, 110.0, 84.0, 90.0]

    res = compute_equity_metrics("TEST", timestamps, highs, lows, closes)
    assert res["peak_high"] == 120.0
    assert res["post_peak_low"] == 80.0
    assert res["last_close"] == 90.0
    assert res["drawdown_from_peak_pct"] == -25.0
    assert res["max_drawdown_pct"] == -33.3
    assert res["day_return_pct"] == 7.14


def test_find_relative_divergences_flags_outliers_above_threshold():
    sample = [
        {"symbol": "^GSPC", "day_return_pct": 0.01},
        {"symbol": "^IXIC", "day_return_pct": 0.16},
        {"symbol": "MSFT", "day_return_pct": -3.98},
        {"symbol": "MU", "day_return_pct": 11.11},
        {"symbol": "GOOGL", "day_return_pct": -0.71},
    ]
    alerts = find_relative_divergences(sample, threshold_pct=3.0)
    symbols = [a["symbol"] for a in alerts]
    assert symbols == ["MU", "MSFT"]
    assert alerts[1]["direction"] == "negative"


def test_compute_payrolls_summary_calculates_mom_and_3m_avg():
    desc_rows = [
        {"year": "2026", "periodName": "November", "value": "159209"},
        {"year": "2026", "periodName": "October", "value": "159215"},
        {"year": "2026", "periodName": "September", "value": "159071"},
        {"year": "2026", "periodName": "August", "value": "159068"},
        {"year": "2026", "periodName": "July", "value": "158882"},
    ]
    out = compute_payrolls_summary(desc_rows)
    assert len(out) == 4
    assert out[-1]["mom_change_k"] == -6
    # (186 + 3 - 6) / 3 = 61.0 -> wait: Oct=144, Sep=3, Nov=-6 -> (3 + 144 - 6)/3 = 47.0
    assert out[-1]["rolling_3m_k"] == 47.0


def test_build_required_search_queries_includes_tier2_and_divergences():
    divs = [{"symbol": "MSFT", "relative_vs_spx_pct": -3.99, "direction": "negative"}]
    queries = build_required_search_queries("2026-12-09", divs)
    joined = " ".join(q["query"] for q in queries)
    assert "Nscale" in joined
    assert "TSMC CoWoS" in joined
    assert "MSFT stock news" in joined
