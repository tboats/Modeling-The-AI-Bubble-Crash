"""
Shared Navigation Bar & Live Monitor Callout Helpers
Ensures unified navigation across all three interactive pages of the AI Bubble Crash suite:
1. Core Crash Model (index.html / ai_bubble_burst_report.html)
2. Live Crash Monitor Infographic (ai_bubble_monitor.html)
3. Anthropic Form S-1 Audit (anthropic_s1_evaluation.html)
"""

import json
from pathlib import Path
from typing import Any, Dict


DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "bubble_monitor_status.json"

SUITE_NAV_CSS = """
        .suite-nav {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            background: rgba(13, 20, 36, 0.92);
            border: 1px solid #1e2d47;
            border-radius: 12px;
            padding: 10px 16px;
            margin-bottom: 16px;
        }
        .suite-brand {
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: #94a3b8;
        }
        .suite-links {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }
        .suite-link {
            text-decoration: none;
            font-size: 0.82rem;
            font-weight: 600;
            padding: 6px 12px;
            border-radius: 8px;
            color: #cbd5e1;
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid #283548;
            transition: all 0.15s ease;
        }
        .suite-link:hover {
            color: #ffffff;
            border-color: #38bdf8;
            background: rgba(56, 189, 248, 0.12);
        }
        .suite-link.active {
            color: #ffffff;
            background: rgba(56, 189, 248, 0.2);
            border-color: #38bdf8;
        }
        .suite-pill-score {
            display: inline-block;
            margin-left: 4px;
            padding: 1px 6px;
            border-radius: 999px;
            font-size: 0.72rem;
            background: rgba(245, 158, 11, 0.22);
            color: #fbbf24;
            border: 1px solid rgba(245, 158, 11, 0.45);
        }
        .monitor-banner {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            background: linear-gradient(90deg, rgba(245, 158, 11, 0.12) 0%, rgba(239, 68, 68, 0.10) 100%);
            border: 1px solid rgba(245, 158, 11, 0.42);
            border-radius: 12px;
            padding: 12px 18px;
            margin-bottom: 18px;
        }
        .monitor-banner-text {
            font-size: 0.88rem;
            color: #e2e8f0;
        }
        .monitor-banner-cta {
            text-decoration: none;
            font-size: 0.82rem;
            font-weight: 700;
            padding: 7px 14px;
            border-radius: 8px;
            background: #f59e0b;
            color: #090d16;
            white-space: nowrap;
        }
        .monitor-banner-cta:hover {
            background: #fbbf24;
        }
"""


def get_monitor_summary(data_path: Path | None = None) -> Dict[str, Any]:
    """Read current composite score, bust probability, and stoplight statuses from JSON."""
    target = data_path or DATA_PATH
    with open(target, "r", encoding="utf-8") as f:
        data = json.load(f)
    signposts = data["signposts"]
    total_w = sum(float(sp["weight"]) for sp in signposts)
    score = round(sum(float(sp["score"]) * float(sp["weight"]) for sp in signposts) / total_w) if total_w > 0 else 0
    return {
        "as_of_display": data["metadata"]["as_of_display"],
        "score": score,
        "bust_prob_pct": data["regime_assessment"]["earnings_bust_probability_pct"],
        "headline": data["regime_assessment"]["headline"],
        "probability_justification": data["regime_assessment"].get("probability_justification", ""),
        "latest_mover": data["regime_assessment"].get("latest_mover", ""),
        "lights": {sp["id"]: sp["status"] for sp in signposts},
    }


def render_suite_nav(
    active_page: str,
    docs_prefix: str = "",
    core_href: str = "ai_bubble_burst_report.html",
) -> str:
    """Render shared top navigation links across Core Model, Live Monitor, and Anthropic S-1."""
    summary = get_monitor_summary()
    pages = [
        ("core", "📊 Core Crash Model", core_href, ""),
        (
            "monitor",
            "🚦 Live Crash Monitor",
            f"{docs_prefix}ai_bubble_monitor.html",
            f'<span class="suite-pill-score">{summary["score"]}/100 • {summary["bust_prob_pct"]}% Bust</span>',
        ),
        ("s1", "📄 Anthropic S-1 Audit", f"{docs_prefix}anthropic_s1_evaluation.html", ""),
    ]
    links = []
    for key, label, href, suffix in pages:
        cls = "suite-link active" if key == active_page else "suite-link"
        links.append(f'<a class="{cls}" href="{href}">{label}{suffix}</a>')
    return (
        '<nav class="suite-nav">'
        '<div class="suite-brand">Modeling the AI Bubble Crash</div>'
        f'<div class="suite-links">{"".join(links)}</div>'
        "</nav>"
    )


def render_monitor_callout_banner(docs_prefix: str = "") -> str:
    """Render a live status banner linking from the core report to the crash monitor infographic."""
    summary = get_monitor_summary()
    dot_map = {"green": "🟢", "amber": "🟡", "red": "🔴"}
    lights = summary["lights"]
    light_strip = (
        f'{dot_map.get(lights.get("capex_guidance", "green"), "⚪")} CapEx &bull; '
        f'{dot_map.get(lights.get("supply_chain_bullwhip", "green"), "⚪")} Silicon &bull; '
        f'{dot_map.get(lights.get("credit_spreads", "red"), "⚪")} Credit &bull; '
        f'{dot_map.get(lights.get("macro_valuation", "amber"), "⚪")} Macro'
    )
    why_html = (
        f'<div style="font-size:0.8rem; color:#cbd5e1; margin-top:4px; line-height:1.45;">'
        f'<strong style="color:#f87171;">Why {summary["bust_prob_pct"]}% Bust Risk:</strong> {summary["probability_justification"]} '
        f'<span style="color:#94a3b8;">|</span> <strong style="color:#38bdf8;">Latest Mover:</strong> {summary["latest_mover"]}'
        "</div>"
        if summary["probability_justification"]
        else ""
    )
    return (
        '<div class="monitor-banner">'
        '<div style="flex:1; min-width:260px;">'
        f'<div class="monitor-banner-text">'
        f'<strong style="color:#fbbf24;">🚦 Live Monitor ({summary["as_of_display"]}):</strong> '
        f'Composite Risk <strong>{summary["score"]}/100</strong> &bull; '
        f'Earnings-Bust Prob. <strong>{summary["bust_prob_pct"]}%</strong> &bull; '
        f'{light_strip}'
        "</div>"
        f"{why_html}"
        "</div>"
        f'<a class="monitor-banner-cta" href="{docs_prefix}ai_bubble_monitor.html">Open Live Crash Monitor &rarr;</a>'
        "</div>"
    )
