"""
Tests for the AI Bubble Crash Monitor infographic generator and state schema.
"""

from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from generate_monitor_infographic import (
    build_cds_series,
    build_payrolls_series,
    build_trajectory_series,
    compute_composite_score,
    generate_monitor_html,
    load_monitor_status,
)


def test_load_monitor_status_weights_sum_to_one():
    data = load_monitor_status()
    weights = [sp["weight"] for sp in data["signposts"]]
    assert abs(sum(weights) - 1.0) < 1e-6


def test_build_cds_and_payrolls_series():
    data = load_monitor_status()
    cds = build_cds_series(data["cds_history"])
    assert len(cds["crwv"]) >= 5
    assert len(cds["orcl"]) >= 8
    assert len(cds["nvda"]) >= 6
    assert cds["orcl"][-1]["y"] == 400.0

    payrolls = build_payrolls_series(data["payrolls_history"], window=12)
    assert len(payrolls["labels"]) == 12
    assert payrolls["labels"][-1] == "Nov 26"
    assert payrolls["changes"][-1] == -6
    # 3M rolling average for Nov 26: (3 + 144 - 6) / 3 = 47.0
    assert payrolls["rolling_3m"][-1] == 47.0


def test_build_trajectory_series_uses_proportional_linear_months():
    data = load_monitor_status()
    series = build_trajectory_series(
        data["metadata"]["cycle_peak_date"], data["trajectory_comparison"]
    )
    actual_x = [pt["x"] for pt in series["actual_close"]]
    assert actual_x[0] == 0.0
    assert 0.9 < actual_x[1] < 1.1  # Nov 5 is ~1 month after Oct 6
    assert 1.5 < actual_x[2] < 1.8  # Nov 25 is ~1.64 months after Oct 6
    assert 1.65 < actual_x[3] < 1.85  # Nov 27 is ~1.71 months after Oct 6
    assert 1.9 < actual_x[4] < 2.05  # Dec 4 is ~1.94 months after Oct 6
    assert 2.05 < actual_x[5] < 2.2  # Dec 9 is ~2.10 months after Oct 6


def test_compute_composite_score_matches_weighted_formula():
    sample = [
        {"weight": 0.35, "score": 42},
        {"weight": 0.30, "score": 35},
        {"weight": 0.25, "score": 88},
        {"weight": 0.10, "score": 78},
    ]
    # 14.7 + 10.5 + 22.0 + 7.8 = 55.0 -> 55
    assert compute_composite_score(sample) == 55


def test_generate_monitor_html_contains_expected_sections_and_clean_currency():
    html = generate_monitor_html()
    assert "AI Bubble Crash Monitor" in html
    assert "Regime Probability Split" in html
    assert "Regime Odds" not in html
    assert "55" in html
    assert "Nscale halted work" in html
    assert "4.00%–4.25%" in html
    assert "actualVsModelChart" in html
    assert "cdsHistoryChart" in html
    assert "payrollsHistoryChart" in html
    # Guard against literal escaped dollar signs leaking into rendered HTML
    assert "\\$" not in html
