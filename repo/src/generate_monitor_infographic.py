"""
AI Bubble Crash Monitor Infographic Generator
Reads repo/data/bubble_monitor_status.json and compiles a visual executive infographic
showing composite burst risk, regime probabilities, stoplight signposts, transmission pipeline,
and actual S&P 500 trajectory vs. modeled crash corridors.
"""

from datetime import datetime
import json
import math
from pathlib import Path
from typing import Any, Dict, List
import sys

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from suite_nav import SUITE_NAV_CSS, render_suite_nav

DATA_DIR = SRC_DIR.parent / "data"
DOCS_DIR = SRC_DIR.parent.parent / "docs"

STATUS_STYLES: Dict[str, Dict[str, str]] = {
    "green": {
        "hex": "#10b981",
        "bg": "rgba(16, 185, 129, 0.08)",
        "border": "rgba(16, 185, 129, 0.35)",
        "pill_bg": "rgba(16, 185, 129, 0.16)",
        "text": "#34d399",
    },
    "amber": {
        "hex": "#f59e0b",
        "bg": "rgba(245, 158, 11, 0.08)",
        "border": "rgba(245, 158, 11, 0.35)",
        "pill_bg": "rgba(245, 158, 11, 0.16)",
        "text": "#fbbf24",
    },
    "red": {
        "hex": "#ef4444",
        "bg": "rgba(239, 68, 68, 0.10)",
        "border": "rgba(239, 68, 68, 0.45)",
        "pill_bg": "rgba(239, 68, 68, 0.18)",
        "text": "#f87171",
    },
    "idle": {
        "hex": "#64748b",
        "bg": "rgba(100, 116, 139, 0.07)",
        "border": "rgba(100, 116, 139, 0.28)",
        "pill_bg": "rgba(100, 116, 139, 0.16)",
        "text": "#94a3b8",
    },
}


def load_monitor_status(data_path: Path | None = None) -> Dict[str, Any]:
    """Load the structured AI bubble monitor status JSON."""
    target = data_path or (DATA_DIR / "bubble_monitor_status.json")
    with open(target, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_composite_score(signposts: List[Dict[str, Any]]) -> int:
    """Compute weighted composite burst risk score (0–100) from stoplight signposts."""
    total_weight = sum(float(sp["weight"]) for sp in signposts)
    if total_weight <= 0:
        return 0
    weighted_sum = sum(float(sp["score"]) * float(sp["weight"]) for sp in signposts)
    return round(weighted_sum / total_weight)


def _arc_point(cx: float, cy: float, r: float, pct: float) -> tuple[float, float]:
    """Return (x, y) on upper semi-circle where pct=0.0 is left and pct=1.0 is right."""
    theta = math.pi * (1.0 - max(0.0, min(1.0, pct)))
    return (cx + r * math.cos(theta), cy - r * math.sin(theta))


def build_risk_gauge_svg(score: int, status_label: str) -> str:
    """Render an inline SVG semi-circular gauge with an unobstructed center score and arc marker."""
    cx, cy, r = 150.0, 132.0, 96.0
    zones = [
        (0.00, 0.25, "#10b981"),
        (0.25, 0.50, "#f59e0b"),
        (0.50, 0.75, "#f97316"),
        (0.75, 1.00, "#ef4444"),
    ]
    arcs = []
    for start_p, end_p, color in zones:
        p0 = start_p + (0.008 if start_p > 0 else 0.0)
        p1 = end_p - (0.008 if end_p < 1 else 0.0)
        x0, y0 = _arc_point(cx, cy, r, p0)
        x1, y1 = _arc_point(cx, cy, r, p1)
        arcs.append(
            f'<path d="M {x0:.1f} {y0:.1f} A {r:.1f} {r:.1f} 0 0 1 {x1:.1f} {y1:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="16" stroke-linecap="butt" opacity="0.88"/>'
        )

    pct = max(0.0, min(1.0, score / 100.0))
    theta = math.pi * (1.0 - pct)
    marker_x, marker_y = _arc_point(cx, cy, r, pct)
    outer_tip_x, outer_tip_y = _arc_point(cx, cy, r + 13.0, pct)
    inner_tip_x, inner_tip_y = _arc_point(cx, cy, r - 14.0, pct)
    perp_x = 5.5 * math.cos(theta + math.pi / 2.0)
    perp_y = -5.5 * math.sin(theta + math.pi / 2.0)

    if score < 25:
        score_color = "#34d399"
    elif score < 50:
        score_color = "#fbbf24"
    elif score < 75:
        score_color = "#fb923c"
    else:
        score_color = "#f87171"

    return f"""
    <svg viewBox="0 0 300 165" class="gauge-svg" aria-label="Composite Bust Risk Gauge">
        <path d="M 54 132 A 96 96 0 0 1 246 132" fill="none" stroke="#1e293b" stroke-width="20"/>
        {''.join(arcs)}
        <text x="34" y="148" fill="#64748b" font-size="10" font-weight="600">0</text>
        <text x="68" y="53" fill="#64748b" font-size="10" font-weight="600">25</text>
        <text x="143" y="23" fill="#64748b" font-size="10" font-weight="600">50</text>
        <text x="219" y="53" fill="#64748b" font-size="10" font-weight="600">75</text>
        <text x="252" y="148" fill="#64748b" font-size="10" font-weight="600">100</text>
        <polygon points="{inner_tip_x:.1f},{inner_tip_y:.1f} {outer_tip_x + perp_x:.1f},{outer_tip_y + perp_y:.1f} {outer_tip_x - perp_x:.1f},{outer_tip_y - perp_y:.1f}" fill="#ffffff"/>
        <circle cx="{marker_x:.1f}" cy="{marker_y:.1f}" r="9" fill="{score_color}" stroke="#ffffff" stroke-width="2.5"/>
        <text x="150" y="114" text-anchor="middle" fill="{score_color}" font-size="38" font-weight="800" style="font-variant-numeric: tabular-nums;">{score}<tspan font-size="16" fill="#64748b">/100</tspan></text>
        <text x="150" y="146" text-anchor="middle" fill="{score_color}" font-size="11.5" font-weight="700" letter-spacing="0.09em">{status_label}</text>
    </svg>
    """


def build_stoplight_svg(active_status: str) -> str:
    """Render a vertical 3-bulb traffic light SVG highlighting the active status."""
    bulbs = [
        ("red", 18, "#ef4444"),
        ("amber", 42, "#f59e0b"),
        ("green", 66, "#10b981"),
    ]
    circles = []
    for name, cy, color in bulbs:
        is_on = name == active_status
        opacity = "1.0" if is_on else "0.18"
        halo = (
            f'<circle cx="20" cy="{cy}" r="13" fill="{color}" opacity="0.24"/>'
            if is_on
            else ""
        )
        stroke = f'stroke="{color}" stroke-width="1.5"' if is_on else 'stroke="#334155" stroke-width="1"'
        circles.append(
            f'{halo}<circle cx="20" cy="{cy}" r="8.5" fill="{color}" opacity="{opacity}" {stroke}/>'
        )
    return f"""
    <svg viewBox="0 0 40 84" class="stoplight-svg" aria-label="Stoplight {active_status}">
        <rect x="3" y="2" width="34" height="80" rx="11" fill="#090d16" stroke="#283548" stroke-width="1.5"/>
        {''.join(circles)}
    </svg>
    """


def _small_dot(status: str) -> str:
    """Render a compact colored indicator dot for timeline history rows."""
    style = STATUS_STYLES.get(status, STATUS_STYLES["idle"])
    return (
        f'<span class="hist-dot" style="background:{style["hex"]}; '
        f'box-shadow: 0 0 8px {style["hex"]};" title="{status.upper()}"></span>'
    )


def render_signpost_cards(signposts: List[Dict[str, Any]]) -> str:
    """Generate HTML cards for each stoplight signpost."""
    cards = []
    for sp in signposts:
        st = sp["status"]
        style = STATUS_STYLES.get(st, STATUS_STYLES["idle"])
        bullets = "".join(f"<li>{item}</li>" for item in sp["key_readings"])
        weight_pct = round(float(sp["weight"]) * 100)
        cards.append(
            f"""
            <div class="stoplight-card" style="background:{style['bg']}; border-color:{style['border']};">
                <div class="stoplight-left">
                    {build_stoplight_svg(st)}
                    <div class="weight-tag">Weight: {weight_pct}%</div>
                </div>
                <div class="stoplight-body">
                    <div class="sp-header">
                        <div>
                            <div class="sp-role">SIGNPOST {sp['number']} • {sp['role'].upper()}</div>
                            <h3>{sp['name']}</h3>
                        </div>
                        <div class="sp-score-box">
                            <span class="sp-pill" style="background:{style['pill_bg']}; color:{style['text']}; border: 1px solid {style['border']};">
                                {sp['status_label']}
                            </span>
                            <div class="sp-subscore">Stress Score: <strong style="color:{style['text']};">{sp['score']}/100</strong></div>
                        </div>
                    </div>
                    <div class="mini-meter-track">
                        <div class="mini-meter-fill" style="width:{sp['score']}%; background:{style['hex']};"></div>
                    </div>
                    <ul class="sp-bullets">{bullets}</ul>
                    <div class="flip-trigger">
                        <strong>Flip Trigger:</strong> {sp['flip_trigger']}
                    </div>
                </div>
            </div>
            """
        )
    return "".join(cards)


def render_pipeline_nodes(nodes: List[Dict[str, Any]]) -> str:
    """Generate horizontal transmission domino cards connected by arrows."""
    parts = []
    for idx, node in enumerate(nodes):
        style = STATUS_STYLES.get(node["status"], STATUS_STYLES["idle"])
        parts.append(
            f"""
            <div class="pipe-node" style="border-color:{style['border']}; background:{style['bg']};">
                <div class="pipe-top">
                    <span class="pipe-step">DOMINO {node['step']}</span>
                    <span class="pipe-badge" style="color:{style['text']}; background:{style['pill_bg']};">{node['badge']}</span>
                </div>
                <div class="pipe-title">{node['title']}</div>
                <div class="pipe-desc">{node['summary']}</div>
            </div>
            """
        )
        if idx < len(nodes) - 1:
            parts.append('<div class="pipe-arrow">➔</div>')
    return "".join(parts)


def render_cohort_bars(cohorts: List[Dict[str, Any]]) -> str:
    """Generate comparative drawdown progress bars (actual vs. modeled full-bust target)."""
    rows = []
    for c in cohorts:
        actual = abs(float(c["actual_drawdown_pct"]))
        low = abs(float(c["intraday_low_pct"]))
        target = abs(float(c["model_full_bust_pct"]))
        pct_of_target = min(100.0, (actual / target) * 100.0) if target > 0 else 0.0
        rows.append(
            f"""
            <div class="cohort-row">
                <div class="cohort-meta">
                    <div>
                        <strong>{c['name']}</strong>
                        <span class="cohort-note">{c['note']}</span>
                    </div>
                    <div class="cohort-nums">
                        <span class="actual-num">Current: {c['actual_drawdown_pct']:.1f}%</span>
                        <span class="low-num">(Low: {c['intraday_low_pct']:.1f}%)</span>
                        <span class="target-num">vs. Full Bust Model: {c['model_full_bust_pct']:.1f}%</span>
                    </div>
                </div>
                <div class="bar-track">
                    <div class="bar-low" style="width:{min(100.0, low):.1f}%;" title="Max Intraday Drawdown"></div>
                    <div class="bar-actual" style="width:{min(100.0, actual):.1f}%;" title="Current Drawdown"></div>
                    <div class="bar-target-marker" style="left:{min(99.0, target):.1f}%;" title="Full Bust Target: {c['model_full_bust_pct']:.1f}%"></div>
                </div>
                <div class="bar-caption">Progress toward Full Bust Target: <strong>{pct_of_target:.0f}%</strong></div>
            </div>
            """
        )
    return "".join(rows)


def render_history_rows(history: List[Dict[str, Any]]) -> str:
    """Generate table rows for historical snapshot progression."""
    rows = []
    for item in history:
        rows.append(
            f"""
            <tr>
                <td><strong>{item['date']}</strong><br><span class="muted">{item['event']}</span></td>
                <td class="num">{item['spx_level']:,.2f}<br><span class="muted">({item['spx_drawdown_pct']:+.1f}%)</span></td>
                <td class="center">{_small_dot(item['capex_light'])}</td>
                <td class="center">{_small_dot(item['supply_light'])}</td>
                <td class="center">{_small_dot(item['credit_light'])}</td>
                <td class="center">{_small_dot(item['macro_light'])}</td>
                <td class="num"><strong>{item['composite_score']}/100</strong></td>
                <td class="num"><strong>{item['bust_prob_pct']}%</strong></td>
                <td>{item['takeaway']}</td>
            </tr>
            """
        )
    return "".join(rows)


def render_watchlist(items: List[Dict[str, Any]]) -> str:
    """Generate compact upcoming catalyst cards."""
    cards = []
    for it in items:
        cards.append(
            f"""
            <div class="watch-card">
                <div class="watch-window">{it['window']}</div>
                <div class="watch-title">{it['catalyst']}</div>
                <div class="watch-desc">{it['watch_for']}</div>
            </div>
            """
        )
    return "".join(cards)


def build_trajectory_series(peak_date_str: str, traj: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """Convert model milestones and dated actual snapshots onto a true linear months axis."""
    peak_dt = datetime.strptime(peak_date_str, "%Y-%m-%d")
    months = traj["model_months"]

    def _model_pts(values: List[float]) -> List[Dict[str, Any]]:
        return [{"x": m, "y": y, "label": f"Month {m}"} for m, y in zip(months, values)]

    actual_close: List[Dict[str, Any]] = []
    actual_low: List[Dict[str, Any]] = []
    for pt in traj["actual_points"]:
        dt = datetime.strptime(pt["date"], "%Y-%m-%d")
        elapsed_months = round((dt - peak_dt).days / 30.4375, 2)
        actual_close.append({"x": elapsed_months, "y": pt["close_pct"], "label": pt["label"]})
        actual_low.append({"x": elapsed_months, "y": pt["intraday_low_pct"], "label": f"{pt['label']} Low"})

    return {
        "mild": _model_pts(traj["model_mild_pct"]),
        "base": _model_pts(traj["model_base_pct"]),
        "systemic": _model_pts(traj["model_systemic_pct"]),
        "actual_close": actual_close,
        "actual_low": actual_low,
    }


def _date_to_2026_month_index(date_str: str) -> float:
    """Convert YYYY-MM-DD to continuous 0-based month index in 2026 (0.0 = Jan 1, 2026)."""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return round((dt.year - 2026) * 12 + (dt.month - 1) + (dt.day - 1) / 30.4375, 2)


def build_cds_series(cds_data: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """Convert dated 5Y CDS milestones into proportional linear 2026 month series."""
    def _pts(key: str) -> List[Dict[str, Any]]:
        return [
            {"x": _date_to_2026_month_index(pt["date"]), "y": pt["bps"], "label": pt["label"]}
            for pt in cds_data.get(key, [])
        ]

    return {
        "crwv": _pts("crwv_5y_cds_bps"),
        "orcl": _pts("orcl_5y_cds_bps"),
        "nvda": _pts("nvda_5y_cds_bps"),
        "source_note": cds_data.get("source_note", ""),
    }


def build_payrolls_series(payrolls_data: Dict[str, Any], window: int = 12) -> Dict[str, Any]:
    """Compute 3-month rolling average and return trailing `window` months of BLS payrolls."""
    rows = payrolls_data.get("monthly_mom_k", [])
    changes = [float(r["change_k"]) for r in rows]
    rolling_3m: List[float | None] = []
    for idx in range(len(rows)):
        if idx < 2:
            rolling_3m.append(None)
        else:
            rolling_3m.append(round(sum(changes[idx - 2 : idx + 1]) / 3.0, 1))

    sliced_rows = rows[-window:]
    sliced_avg = rolling_3m[-window:]
    return {
        "labels": [r["label"] for r in sliced_rows],
        "changes": [r["change_k"] for r in sliced_rows],
        "rolling_3m": sliced_avg,
        "source_note": payrolls_data.get("source_note", ""),
    }


def build_bust_probability_series(
    peak_date_str: str,
    history_log: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Convert checkpoint history log into a linear days-from-peak bust probability series."""
    peak_dt = datetime.strptime(peak_date_str, "%Y-%m-%d")
    points: List[Dict[str, Any]] = []
    max_day = 60
    for row in history_log:
        dt = datetime.strptime(row["date"], "%Y-%m-%d")
        days = (dt - peak_dt).days
        max_day = max(max_day, days)
        points.append(
            {
                "x": days,
                "y": row["bust_prob_pct"],
                "score": row["composite_score"],
                "label": f"{row['date']} • {row['event']}",
            }
        )
    # Pad right edge cleanly to next 15-day tick multiple (at least 65)
    axis_max = max(65, ((max_day // 15) + 1) * 15)
    return {
        "points": points,
        "axis_max": axis_max,
        "threshold": [{"x": 0, "y": 50}, {"x": axis_max, "y": 50}],
    }


def generate_monitor_html(
    data: Dict[str, Any] | None = None,
    core_href: str = "ai_bubble_burst_report.html",
) -> str:
    """Compile the complete standalone AI Bubble Crash Monitor HTML infographic."""
    status = data or load_monitor_status()
    meta = status["metadata"]
    bench = status["market_benchmark"]
    regime = status["regime_assessment"]
    signposts = status["signposts"]
    traj_series = build_trajectory_series(meta["cycle_peak_date"], status["trajectory_comparison"])
    cds_series = build_cds_series(status.get("cds_history", {}))
    payrolls_series = build_payrolls_series(status.get("payrolls_history", {}))
    bust_prob_series = build_bust_probability_series(meta["cycle_peak_date"], status["history_log"])

    composite_score = compute_composite_score(signposts)
    spx_drawdown_pct = ((bench["spx_current_close"] / bench["spx_peak_high"]) - 1.0) * 100.0
    spx_low_pct = ((bench["spx_2mo_low"] / bench["spx_peak_high"]) - 1.0) * 100.0
    ndx_drawdown_pct = ((bench["ndx_current_close"] / bench["ndx_peak_high"]) - 1.0) * 100.0
    ndx_low_pct = ((bench["ndx_2mo_low"] / bench["ndx_peak_high"]) - 1.0) * 100.0

    gauge_svg = build_risk_gauge_svg(composite_score, regime["overall_status"])
    if composite_score < 25:
        headline_color = "#34d399"
    elif composite_score < 50:
        headline_color = "#fbbf24"
    elif composite_score < 75:
        headline_color = "#fb923c"
    else:
        headline_color = "#f87171"
    signpost_cards_html = render_signpost_cards(signposts)
    pipeline_html = render_pipeline_nodes(status["transmission_pipeline"])
    cohort_bars_html = render_cohort_bars(status["cohort_telemetry"])
    history_rows_html = render_history_rows(status["history_log"])
    watchlist_html = render_watchlist(status["next_30d_watchlist"])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{meta['title']} — {meta['as_of_display']}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/hammerjs@2.0.8/hammer.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-zoom@2.0.1/dist/chartjs-plugin-zoom.min.js"></script>
    <style>
        :root {{
            --bg-canvas: #060a13;
            --bg-panel: #0d1424;
            --bg-subpanel: #111b30;
            --border: #1e2d47;
            --text-main: #f1f5f9;
            --text-muted: #94a3b8;
            --cyan: #38bdf8;
            --green: #10b981;
            --amber: #f59e0b;
            --red: #ef4444;
        }}
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
            background-color: var(--bg-canvas);
            background-image:
                radial-gradient(circle at 15% 10%, rgba(56, 189, 248, 0.08), transparent 35%),
                radial-gradient(circle at 85% 15%, rgba(239, 68, 68, 0.08), transparent 35%);
            color: var(--text-main);
            line-height: 1.45;
            padding: 20px;
        }}
        .infographic {{
            max-width: 1280px;
            margin: 0 auto;
            display: flex;
            flex-direction: column;
            gap: 18px;
        }}

        /* TOP BANNER */
        .banner {{
            background: linear-gradient(135deg, #0f172a 0%, #162036 100%);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 20px 24px;
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
        }}
        .banner-left h1 {{
            font-size: 1.65rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            background: linear-gradient(90deg, #f8fafc 0%, #38bdf8 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .banner-left p {{
            color: var(--text-muted);
            font-size: 0.9rem;
            margin-top: 3px;
        }}
        .banner-kpis {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }}
        .mini-kpi {{
            background: rgba(6, 10, 19, 0.65);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 8px 14px;
            min-width: 135px;
        }}
        .mini-kpi .lbl {{
            font-size: 0.68rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: var(--text-muted);
        }}
        .mini-kpi .val {{
            font-size: 1.05rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            margin-top: 2px;
        }}
        .mini-kpi .sub {{
            font-size: 0.72rem;
            color: var(--text-muted);
        }}

        /* HERO GRID: GAUGE + TRAJECTORY */
        .hero-grid {{
            display: grid;
            grid-template-columns: 420px 1fr;
            gap: 18px;
        }}
        .panel {{
            background: var(--bg-panel);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 20px;
        }}
        .panel-title {{
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--cyan);
            font-weight: 700;
            margin-bottom: 10px;
        }}

        /* GAUGE CARD */
        .gauge-panel {{
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: space-between;
            text-align: center;
        }}
        .gauge-svg {{
            width: 100%;
            max-width: 295px;
            height: auto;
        }}
        .regime-headline {{
            font-size: 1.08rem;
            font-weight: 700;
            color: #fbbf24;
            margin-top: 2px;
        }}
        .regime-phase {{
            font-size: 0.78rem;
            color: var(--text-muted);
            margin-top: 4px;
        }}
        .prob-split-box {{
            width: 100%;
            background: var(--bg-subpanel);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 12px 14px;
            margin-top: 12px;
            text-align: left;
        }}
        .prob-header {{
            display: flex;
            justify-content: space-between;
            font-size: 0.78rem;
            margin-bottom: 6px;
        }}
        .prob-bar {{
            height: 12px;
            border-radius: 999px;
            overflow: hidden;
            display: flex;
            background: #1e293b;
        }}
        .prob-reset {{
            background: linear-gradient(90deg, #0284c7, #38bdf8);
        }}
        .prob-bust {{
            background: linear-gradient(90deg, #f97316, #ef4444);
        }}
        .prob-legend {{
            display: flex;
            justify-content: space-between;
            font-size: 0.74rem;
            margin-top: 6px;
            color: var(--text-muted);
        }}
        .narrative-box {{
            font-size: 0.8rem;
            color: #cbd5e1;
            margin-top: 10px;
            line-height: 1.45;
            text-align: left;
        }}

        /* TRAJECTORY PANEL */
        .chart-panel {{
            display: flex;
            flex-direction: column;
        }}
        .chart-sub {{
            font-size: 0.8rem;
            color: var(--text-muted);
            margin-bottom: 10px;
        }}
        .chart-wrap {{
            position: relative;
            flex: 1;
            min-height: 225px;
            max-height: 255px;
        }}
        .mini-prob-section {{
            margin-top: 14px;
            padding-top: 12px;
            border-top: 1px solid var(--border);
        }}
        .mini-prob-head {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 6px;
        }}
        .mini-prob-title {{
            font-size: 0.74rem;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: #fb923c;
            font-weight: 700;
        }}
        .mini-prob-meta {{
            font-size: 0.73rem;
            color: var(--text-muted);
        }}
        .mini-prob-wrap {{
            position: relative;
            height: 125px;
        }}
        .rationale-strip {{
            background: linear-gradient(90deg, rgba(249, 115, 22, 0.12) 0%, rgba(56, 189, 248, 0.08) 100%);
            border: 1px solid rgba(249, 115, 22, 0.4);
            border-left: 4px solid #f97316;
            border-radius: 12px;
            padding: 12px 18px;
            font-size: 0.86rem;
            color: #e2e8f0;
            line-height: 1.5;
        }}
        .rationale-strip .mover-line {{
            margin-top: 4px;
            font-size: 0.82rem;
            color: #cbd5e1;
        }}
        .chart-head-row {{
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
            margin-bottom: 6px;
        }}
        .chart-head-row .panel-title {{
            margin-bottom: 0;
        }}
        .zoom-controls {{
            display: flex;
            flex-wrap: wrap;
            gap: 5px;
        }}
        .zoom-btn {{
            background: rgba(56, 189, 248, 0.12);
            color: #38bdf8;
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 6px;
            padding: 3px 8px;
            font-size: 0.72rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.12s ease;
        }}
        .zoom-btn:hover, .zoom-btn.active {{
            background: rgba(56, 189, 248, 0.25);
            border-color: #38bdf8;
            color: #ffffff;
        }}
        .zoom-btn.reset {{
            background: rgba(255, 255, 255, 0.05);
            color: #cbd5e1;
            border-color: var(--border);
        }}
        .zoom-btn.reset:hover {{
            background: rgba(255, 255, 255, 0.12);
            color: #ffffff;
        }}

        /* STOPLIGHT GRID */
        .section-head {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 10px;
        }}
        .section-head h2 {{
            font-size: 1.05rem;
            font-weight: 700;
            letter-spacing: -0.01em;
        }}
        .section-head span {{
            font-size: 0.78rem;
            color: var(--text-muted);
        }}
        .stoplight-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 14px;
        }}
        .stoplight-card {{
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 14px 16px;
            display: flex;
            gap: 14px;
            align-items: flex-start;
        }}
        .stoplight-left {{
            display: flex;
            flex-direction: column;
            align-items: center;
            flex-shrink: 0;
        }}
        .stoplight-svg {{
            width: 40px;
            height: 84px;
        }}
        .weight-tag {{
            font-size: 0.68rem;
            color: var(--text-muted);
            margin-top: 6px;
            font-weight: 600;
        }}
        .stoplight-body {{
            flex: 1;
            min-width: 0;
        }}
        .sp-header {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 8px;
        }}
        .sp-role {{
            font-size: 0.68rem;
            color: var(--text-muted);
            letter-spacing: 0.05em;
            font-weight: 700;
        }}
        .sp-header h3 {{
            font-size: 1rem;
            font-weight: 700;
            margin-top: 1px;
        }}
        .sp-score-box {{
            text-align: right;
            flex-shrink: 0;
        }}
        .sp-pill {{
            display: inline-block;
            font-size: 0.68rem;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 999px;
            letter-spacing: 0.03em;
        }}
        .sp-subscore {{
            font-size: 0.72rem;
            color: var(--text-muted);
            margin-top: 3px;
        }}
        .mini-meter-track {{
            height: 5px;
            background: rgba(15, 23, 42, 0.8);
            border-radius: 999px;
            overflow: hidden;
            margin: 8px 0;
        }}
        .mini-meter-fill {{
            height: 100%;
            border-radius: 999px;
        }}
        .sp-bullets {{
            padding-left: 16px;
            font-size: 0.8rem;
            color: #cbd5e1;
            line-height: 1.45;
        }}
        .sp-bullets li {{
            margin-bottom: 3px;
        }}
        .flip-trigger {{
            margin-top: 8px;
            padding-top: 7px;
            border-top: 1px dashed rgba(148, 163, 184, 0.2);
            font-size: 0.75rem;
            color: var(--text-muted);
        }}

        /* TRANSMISSION PIPELINE */
        .pipeline-row {{
            display: flex;
            align-items: stretch;
            gap: 10px;
        }}
        .pipe-node {{
            flex: 1;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 12px 14px;
        }}
        .pipe-top {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 6px;
        }}
        .pipe-step {{
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--text-muted);
        }}
        .pipe-badge {{
            font-size: 0.65rem;
            font-weight: 700;
            padding: 2px 7px;
            border-radius: 999px;
        }}
        .pipe-title {{
            font-size: 0.92rem;
            font-weight: 700;
            margin-bottom: 4px;
        }}
        .pipe-desc {{
            font-size: 0.77rem;
            color: #cbd5e1;
        }}
        .pipe-arrow {{
            display: flex;
            align-items: center;
            color: var(--text-muted);
            font-size: 1.2rem;
            font-weight: 700;
        }}

        /* LOWER 2-COL GRID: COHORT PROGRESS + WATCHLIST */
        .bottom-grid, .series-grid {{
            display: grid;
            grid-template-columns: 1.25fr 0.75fr;
            gap: 18px;
        }}
        .series-grid {{
            grid-template-columns: repeat(2, 1fr);
        }}
        .series-chart-wrap {{
            position: relative;
            height: 270px;
        }}
        .cohort-row {{
            margin-bottom: 14px;
        }}
        .cohort-row:last-child {{
            margin-bottom: 0;
        }}
        .cohort-meta {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            flex-wrap: wrap;
            gap: 6px;
            font-size: 0.82rem;
            margin-bottom: 5px;
        }}
        .cohort-note {{
            display: block;
            font-size: 0.74rem;
            color: var(--text-muted);
        }}
        .cohort-nums {{
            font-variant-numeric: tabular-nums;
            font-size: 0.78rem;
        }}
        .actual-num {{
            color: #38bdf8;
            font-weight: 700;
        }}
        .low-num {{
            color: #f87171;
        }}
        .target-num {{
            color: var(--text-muted);
            margin-left: 6px;
        }}
        .bar-track {{
            position: relative;
            height: 12px;
            background: #162033;
            border-radius: 6px;
            overflow: visible;
        }}
        .bar-low {{
            position: absolute;
            top: 0;
            left: 0;
            height: 100%;
            background: rgba(239, 68, 68, 0.35);
            border-radius: 6px;
        }}
        .bar-actual {{
            position: absolute;
            top: 0;
            left: 0;
            height: 100%;
            background: linear-gradient(90deg, #0284c7, #38bdf8);
            border-radius: 6px;
        }}
        .bar-target-marker {{
            position: absolute;
            top: -3px;
            width: 3px;
            height: 18px;
            background: #f59e0b;
            border-radius: 2px;
        }}
        .bar-caption {{
            font-size: 0.71rem;
            color: var(--text-muted);
            margin-top: 3px;
            text-align: right;
        }}

        .watch-card {{
            background: var(--bg-subpanel);
            border: 1px solid var(--border);
            border-left: 3px solid var(--amber);
            border-radius: 8px;
            padding: 10px 12px;
            margin-bottom: 10px;
        }}
        .watch-card:last-child {{
            margin-bottom: 0;
        }}
        .watch-window {{
            font-size: 0.68rem;
            font-weight: 700;
            color: #fbbf24;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
        .watch-title {{
            font-size: 0.88rem;
            font-weight: 700;
            margin: 2px 0;
        }}
        .watch-desc {{
            font-size: 0.77rem;
            color: #cbd5e1;
        }}

        /* HISTORY TABLE */
        .hist-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.8rem;
        }}
        .hist-table th {{
            text-align: left;
            color: var(--text-muted);
            font-size: 0.7rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            padding: 8px 10px;
            border-bottom: 1px solid var(--border);
        }}
        .hist-table td {{
            padding: 9px 10px;
            border-bottom: 1px solid rgba(30, 45, 71, 0.55);
            vertical-align: middle;
        }}
        .hist-table .num {{
            text-align: right;
            font-variant-numeric: tabular-nums;
        }}
        .hist-table .center {{
            text-align: center;
        }}
        .muted {{
            color: var(--text-muted);
            font-size: 0.72rem;
        }}
        .hist-dot {{
            display: inline-block;
            width: 11px;
            height: 11px;
            border-radius: 50%;
        }}

        .footer {{
            display: flex;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 10px;
            font-size: 0.75rem;
            color: var(--text-muted);
            padding: 4px 6px 12px 6px;
        }}
        .footer code {{
            background: var(--bg-panel);
            border: 1px solid var(--border);
            padding: 2px 6px;
            border-radius: 5px;
            color: var(--cyan);
        }}

        @media (max-width: 980px) {{
            .hero-grid, .stoplight-grid, .bottom-grid, .series-grid {{
                grid-template-columns: 1fr;
            }}
            .pipeline-row {{
                flex-direction: column;
            }}
            .pipe-arrow {{
                transform: rotate(90deg);
                justify-content: center;
            }}
        }}
        {SUITE_NAV_CSS}
    </style>
</head>
<body>
<div class="infographic">
    {render_suite_nav("monitor", docs_prefix="", core_href=core_href)}

    <!-- HEADER BANNER -->
    <header class="banner">
        <div class="banner-left">
            <h1>🚦 {meta['title']}</h1>
            <p>{meta['subtitle']}</p>
        </div>
        <div class="banner-kpis">
            <div class="mini-kpi">
                <div class="lbl">Snapshot Date</div>
                <div class="val">{meta['as_of_display']}</div>
                <div class="sub">{meta['weeks_since_peak']} wks post Oct 6 peak</div>
            </div>
            <div class="mini-kpi">
                <div class="lbl">S&amp;P 500 (^GSPC)</div>
                <div class="val" style="color: var(--cyan);">{bench['spx_current_close']:,.2f} <span style="font-size:0.82rem; color:#f87171;">({spx_drawdown_pct:.1f}%)</span></div>
                <div class="sub">Peak: {bench['spx_peak_high']:,.0f} • Low: {bench['spx_2mo_low']:,.0f} ({spx_low_pct:.1f}%)</div>
            </div>
            <div class="mini-kpi">
                <div class="lbl">Nasdaq Composite</div>
                <div class="val" style="color: var(--amber);">{bench['ndx_current_close']:,.0f} <span style="font-size:0.82rem; color:#f87171;">({ndx_drawdown_pct:.1f}%)</span></div>
                <div class="sub">Peak: {bench['ndx_peak_high']:,.0f} • Low: {bench['ndx_2mo_low']:,.0f} ({ndx_low_pct:.1f}%)</div>
            </div>
            <div class="mini-kpi">
                <div class="lbl">Macro / Policy</div>
                <div class="val" style="color: var(--red);">Fed {bench.get('fed_funds_range', '4.00%–4.25%')}</div>
                <div class="sub">CPI {bench.get('nov_cpi_yoy_pct', 3.7):.1f}% • Jobs {bench.get('nov_payrolls_k', -6)}k</div>
            </div>
        </div>
    </header>

    <!-- TOP BUST RISK JUSTIFICATION & LATEST MOVER -->
    <div class="rationale-strip">
        <div>
            <strong style="color:#fb923c;">Why {regime['earnings_bust_probability_pct']}% Earnings Bust Probability:</strong>
            {regime.get('probability_justification', regime['narrative'])}
        </div>
        <div class="mover-line">
            <strong style="color:#38bdf8;">Latest Mover:</strong> {regime.get('latest_mover', '')}
        </div>
    </div>

    <!-- HERO ROW: COMPOSITE GAUGE + ACTUAL VS MODEL TRAJECTORY -->
    <section class="hero-grid">
        <div class="panel gauge-panel">
            <div style="width:100%;">
                <div class="panel-title">Composite Burst Risk Index</div>
                {gauge_svg}
                <div class="regime-headline" style="color:{headline_color};">{regime['headline']}</div>
                <div class="regime-phase">{regime['current_phase']}</div>
            </div>

            <div class="prob-split-box">
                <div class="prob-header">
                    <span><strong>Regime Probability Split</strong></span>
                    <span style="color:#fbbf24;">{regime['probability_delta_3w']}</span>
                </div>
                <div class="prob-bar">
                    <div class="prob-reset" style="width:{regime['valuation_reset_probability_pct']}%;"></div>
                    <div class="prob-bust" style="width:{regime['earnings_bust_probability_pct']}%;"></div>
                </div>
                <div class="prob-legend">
                    <span><strong style="color:#38bdf8;">{regime['valuation_reset_probability_pct']}%</strong> Valuation Reset (&lt;25% drop)</span>
                    <span><strong style="color:#f87171;">{regime['earnings_bust_probability_pct']}%</strong> Earnings Bust (-30% to -52%)</span>
                </div>
            </div>

            <p class="narrative-box">{regime['narrative']}</p>
        </div>

        <div class="panel chart-panel">
            <div class="chart-head-row">
                <div class="panel-title">Where Are We Now? Actual S&amp;P 500 vs. Modeled Crash Corridor</div>
                <div class="zoom-controls">
                    <button type="button" class="zoom-btn" onclick="zoomTrajectory(0, 4, -22, 1, this)">Zoom: Mo 0–4 (Bounds)</button>
                    <button type="button" class="zoom-btn" onclick="zoomTrajectory(0, 12, -48, 2, this)">Mo 0–12</button>
                    <button type="button" class="zoom-btn reset active" onclick="zoomTrajectory(0, 20, -58, 2, this)">Full 20M</button>
                </div>
            </div>
            <p class="chart-sub">
                Actual S&amp;P 500 trajectory from the Oct 6, 2026 peak (7,845) vs. modeled crash cone (-23.1% Mild to -52.2% Systemic). <em>Drag to zoom any region or use buttons; double-click to reset.</em>
            </p>
            <div class="chart-wrap">
                <canvas id="actualVsModelChart"></canvas>
            </div>
            <div class="mini-prob-section">
                <div class="mini-prob-head">
                    <span class="mini-prob-title">Earnings-Driven Bust Probability Over Time</span>
                    <div style="display:flex; align-items:center; gap:8px;">
                        <span class="mini-prob-meta">Oct 6: {status['history_log'][0]['bust_prob_pct']}% &rarr; Current: <strong style="color:#f87171;">{regime['earnings_bust_probability_pct']}%</strong> (Dashed = 50%)</span>
                        <button type="button" class="zoom-btn reset" onclick="resetChartZoom('bust')">Reset</button>
                    </div>
                </div>
                <div class="mini-prob-wrap">
                    <canvas id="bustProbChart"></canvas>
                </div>
            </div>
        </div>
    </section>

    <!-- STOPLIGHT MATRIX -->
    <section class="panel">
        <div class="section-head">
            <h2>🚥 The Four-Light Signpost Dashboard</h2>
            <span>Weighted sum of individual stress scores (0–100) drives the Composite Burst Risk Index</span>
        </div>
        <div class="stoplight-grid">
            {signpost_cards_html}
        </div>
    </section>

    <!-- CREDIT CDS & MACRO PAYROLLS TIME SERIES -->
    <section class="series-grid">
        <div class="panel">
            <div class="chart-head-row">
                <div class="panel-title">Credit Stress Time Series: 5-Year CDS Spreads (Jan–Dec 2026)</div>
                <button type="button" class="zoom-btn reset" onclick="resetChartZoom('cds')">Reset Zoom</button>
            </div>
            <p class="chart-sub">
                Dual scale: Left = CRWV; Right = ORCL &amp; NVDA. Drag to zoom; double-click to reset. {cds_series['source_note']}
            </p>
            <div class="series-chart-wrap">
                <canvas id="cdsHistoryChart"></canvas>
            </div>
        </div>
        <div class="panel">
            <div class="chart-head-row">
                <div class="panel-title">Macro Labor Time Series: US Nonfarm Payrolls (Dec 2025 – Nov 2026)</div>
                <button type="button" class="zoom-btn reset" onclick="resetChartZoom('payrolls')">Reset Zoom</button>
            </div>
            <p class="chart-sub">
                Monthly net job gains/losses (k, SA) &amp; 3M rolling trend. Drag to zoom; double-click to reset.
            </p>
            <div class="series-chart-wrap">
                <canvas id="payrollsHistoryChart"></canvas>
            </div>
        </div>
    </section>

    <!-- TRANSMISSION DOMINOES -->
    <section class="panel">
        <div class="section-head">
            <h2>⛓️ Crash Transmission Map: The Credit-First Inversion</h2>
            <span>Originally modeled as ROIC → CapEx → Credit; currently cracking in Credit BEFORE CapEx cuts</span>
        </div>
        <div class="pipeline-row">
            {pipeline_html}
        </div>
    </section>

    <!-- COHORT PROGRESS + NEXT 30D WATCHLIST -->
    <section class="bottom-grid">
        <div class="panel">
            <div class="section-head">
                <h2>📉 Cohort Drawdown Progress vs. Full Bust Targets</h2>
                <span>Blue = Current • Red Tint = 2-Mo Intraday Low • Gold Tick = Full Bust Target</span>
            </div>
            {cohort_bars_html}
        </div>

        <div class="panel">
            <div class="section-head">
                <h2>🔭 Next 30–90 Day Flip Catalysts</h2>
                <span>Events that move the lights</span>
            </div>
            {watchlist_html}
        </div>
    </section>

    <!-- SNAPSHOT HISTORY LOG -->
    <section class="panel">
        <div class="section-head">
            <h2>🗓️ Monitor Checkpoint Log (Updateable Snapshot History)</h2>
            <span>Tracks progression from October 2026 peak through subsequent evaluations</span>
        </div>
        <div style="overflow-x:auto;">
            <table class="hist-table">
                <thead>
                    <tr>
                        <th>Date / Checkpoint</th>
                        <th class="num">S&amp;P 500</th>
                        <th class="center">CapEx</th>
                        <th class="center">Supply</th>
                        <th class="center">Credit</th>
                        <th class="center">Macro</th>
                        <th class="num">Risk Index</th>
                        <th class="num">Bust Prob.</th>
                        <th>Key Takeaway</th>
                    </tr>
                </thead>
                <tbody>
                    {history_rows_html}
                </tbody>
            </table>
        </div>
    </section>

    <footer class="footer">
        <div>Source Data: <code>repo/data/bubble_monitor_status.json</code> • Generator: <code>repo/src/generate_monitor_infographic.py</code></div>
        <div>To update regularly: append new telemetry &amp; snapshot to JSON, then re-run generator.</div>
    </footer>

</div>

<script>
const monitorCharts = {{}};
function makeZoomConfig(limits) {{
    return {{
        limits: limits || {{}},
        zoom: {{
            drag: {{
                enabled: true,
                backgroundColor: 'rgba(56, 189, 248, 0.14)',
                borderColor: 'rgba(56, 189, 248, 0.7)',
                borderWidth: 1
            }},
            wheel: {{ enabled: false }},
            pinch: {{ enabled: true }},
            mode: 'xy'
        }}
    }};
}}

function formatAxisTick(val, ticks, suffix = '', signed = false, forceInt = false) {{
    if (typeof val !== 'number' || !Number.isFinite(val)) return '';
    let maxDecimals = 0;
    if (!forceInt) {{
        let step = 1;
        if (Array.isArray(ticks) && ticks.length >= 3) {{
            step = Math.abs(ticks[2].value - ticks[1].value) || Math.abs(ticks[1].value - ticks[0].value) || 1;
        }} else if (Array.isArray(ticks) && ticks.length === 2) {{
            step = Math.abs(ticks[1].value - ticks[0].value) || 1;
        }}
        maxDecimals = step >= 1 ? 0 : (step >= 0.1 ? 1 : 2);
    }}
    const rounded = Number(val.toFixed(maxDecimals));
    const clean = Object.is(rounded, -0) ? 0 : rounded;
    const prefix = signed && clean > 0 ? '+' : '';
    return prefix + clean + suffix;
}}

function zoomTrajectory(xMin, xMax, yMin, yMax, btnEl) {{
    const chart = monitorCharts.traj;
    if (!chart) return;
    if (typeof chart.resetZoom === 'function') chart.resetZoom();
    chart.options.scales.x.min = xMin;
    chart.options.scales.x.max = xMax;
    chart.options.scales.x.ticks.stepSize = (xMax - xMin) <= 5 ? 0.5 : 2;
    chart.options.scales.y.min = yMin;
    chart.options.scales.y.max = yMax;
    chart.update();
    if (btnEl) {{
        btnEl.parentElement.querySelectorAll('.zoom-btn').forEach((b) => b.classList.remove('active'));
        btnEl.classList.add('active');
    }}
}}

function resetChartZoom(key) {{
    const chart = monitorCharts[key];
    if (!chart) return;
    if (key === 'traj') {{
        zoomTrajectory(0, 20, -58, 2, null);
        return;
    }}
    if (typeof chart.resetZoom === 'function') chart.resetZoom();
}}

window.addEventListener('DOMContentLoaded', () => {{
    const mild = {json.dumps(traj_series['mild'])};
    const base = {json.dumps(traj_series['base'])};
    const systemic = {json.dumps(traj_series['systemic'])};
    const actualClose = {json.dumps(traj_series['actual_close'])};
    const actualLow = {json.dumps(traj_series['actual_low'])};

    const actualCloseRadii = actualClose.map((_, idx) => (idx === actualClose.length - 1 ? 7 : 4.5));
    const minLowY = Math.min(...actualLow.map((p) => p.y));
    const actualLowRadii = actualLow.map((p) => (p.y === minLowY && p.y < 0 ? 7 : 0));

    const trajCanvas = document.getElementById('actualVsModelChart');
    trajCanvas.addEventListener('dblclick', () => resetChartZoom('traj'));
    monitorCharts.traj = new Chart(trajCanvas, {{
        type: 'line',
        data: {{
            datasets: [
                {{
                    label: 'Model Upper Bound: Mild (-23.1%)',
                    data: mild,
                    borderColor: 'rgba(16, 185, 129, 0.75)',
                    borderDash: [4, 4],
                    borderWidth: 1.8,
                    pointRadius: 2,
                    fill: false
                }},
                {{
                    label: 'Model Lower Bound: Systemic (-52.2%)',
                    data: systemic,
                    borderColor: 'rgba(239, 68, 68, 0.55)',
                    borderDash: [4, 4],
                    borderWidth: 1.8,
                    pointRadius: 2,
                    fill: '-1',
                    backgroundColor: 'rgba(239, 68, 68, 0.11)'
                }},
                {{
                    label: 'Model Base Case (-40.1%)',
                    data: base,
                    borderColor: '#ef4444',
                    borderWidth: 2.5,
                    borderDash: [6, 3],
                    pointRadius: 3,
                    fill: false
                }},
                {{
                    label: 'ACTUAL S&P 500 Close ({spx_drawdown_pct:.1f}% as of {meta['as_of_display']})',
                    data: actualClose,
                    borderColor: '#38bdf8',
                    backgroundColor: '#38bdf8',
                    borderWidth: 4,
                    pointRadius: actualCloseRadii,
                    pointBorderColor: '#ffffff',
                    pointBorderWidth: 2,
                    fill: false
                }},
                {{
                    label: 'ACTUAL Cycle Intraday Low ({spx_low_pct:.1f}%)',
                    data: actualLow,
                    borderColor: '#f59e0b',
                    backgroundColor: '#f59e0b',
                    borderWidth: 0,
                    showLine: false,
                    pointStyle: 'triangle',
                    pointRotation: 180,
                    pointRadius: actualLowRadii,
                    fill: false
                }}
            ]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            interaction: {{
                mode: 'nearest',
                intersect: false
            }},
            plugins: {{
                legend: {{
                    position: 'bottom',
                    labels: {{
                        color: '#94a3b8',
                        font: {{ size: 10.5 }},
                        boxWidth: 18,
                        padding: 10
                    }}
                }},
                tooltip: {{
                    callbacks: {{
                        title: function(items) {{
                            if (!items.length) return '';
                            const raw = items[0].raw;
                            return raw.label + ' (Month ' + raw.x + ')';
                        }},
                        label: function(ctx) {{
                            return ctx.dataset.label + ': ' + ctx.parsed.y.toFixed(1) + '%';
                        }}
                    }}
                }},
                zoom: makeZoomConfig({{
                    x: {{ min: 0, max: 20, minRange: 1 }},
                    y: {{ min: -60, max: 5, minRange: 5 }}
                }})
            }},
            scales: {{
                y: {{
                    max: 2,
                    min: -58,
                    grid: {{ color: 'rgba(30, 45, 71, 0.7)' }},
                    ticks: {{
                        color: '#94a3b8',
                        includeBounds: false,
                        callback: (v, idx, ticks) => formatAxisTick(v, ticks, '%')
                    }},
                    title: {{
                        display: true,
                        text: 'Drawdown from Peak (%)',
                        color: '#94a3b8',
                        font: {{ size: 11 }}
                    }}
                }},
                x: {{
                    type: 'linear',
                    min: 0,
                    max: 20,
                    grid: {{ color: 'rgba(30, 45, 71, 0.4)' }},
                    ticks: {{
                        stepSize: 2,
                        color: '#94a3b8',
                        font: {{ size: 10.5 }},
                        includeBounds: false,
                        callback: (v, idx, ticks) => {{
                            const rounded = Number(v.toFixed(1));
                            const clean = Object.is(rounded, -0) ? 0 : rounded;
                            return clean === 0 ? '0 (Peak)' : 'Mo ' + clean;
                        }}
                    }},
                    title: {{
                        display: true,
                        text: 'Months Elapsed from {meta['cycle_peak_date']} Peak',
                        color: '#94a3b8',
                        font: {{ size: 11 }}
                    }}
                }}
            }}
        }}
    }});

    // CDS History Chart (Dual Y-Axis, Linear 2026 Monthly X-Axis)
    const monthNames2026 = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const cdsCanvas = document.getElementById('cdsHistoryChart');
    cdsCanvas.addEventListener('dblclick', () => resetChartZoom('cds'));
    monitorCharts.cds = new Chart(cdsCanvas, {{
        type: 'line',
        data: {{
            datasets: [
                {{
                    label: 'CRWV 5Y CDS (Left Axis)',
                    data: {json.dumps(cds_series['crwv'])},
                    yAxisID: 'yCrwv',
                    borderColor: '#ef4444',
                    backgroundColor: '#ef4444',
                    borderWidth: 3,
                    pointRadius: 4,
                    tension: 0.15
                }},
                {{
                    label: 'ORCL 5Y CDS (Right Axis)',
                    data: {json.dumps(cds_series['orcl'])},
                    yAxisID: 'yIg',
                    borderColor: '#f59e0b',
                    backgroundColor: '#f59e0b',
                    borderWidth: 2.5,
                    pointRadius: 3.5,
                    tension: 0.15
                }},
                {{
                    label: 'NVDA 5Y CDS (Right Axis)',
                    data: {json.dumps(cds_series['nvda'])},
                    yAxisID: 'yIg',
                    borderColor: '#38bdf8',
                    backgroundColor: '#38bdf8',
                    borderWidth: 2.5,
                    borderDash: [5, 3],
                    pointRadius: 3.5,
                    tension: 0.15
                }}
            ]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            interaction: {{
                mode: 'nearest',
                intersect: false
            }},
            plugins: {{
                legend: {{
                    position: 'bottom',
                    labels: {{ color: '#94a3b8', font: {{ size: 10 }}, boxWidth: 16, padding: 8 }}
                }},
                tooltip: {{
                    callbacks: {{
                        title: (items) => items.length ? items[0].raw.label : '',
                        label: (ctx) => ctx.dataset.label.split(' (')[0] + ': ' + ctx.parsed.y + ' bps'
                    }}
                }},
                zoom: makeZoomConfig({{
                    x: {{ min: 0, max: 11.5, minRange: 1 }},
                    yCrwv: {{ min: 0, max: 1800, minRange: 50 }},
                    yIg: {{ min: 0, max: 550, minRange: 25 }}
                }})
            }},
            scales: {{
                yCrwv: {{
                    type: 'linear',
                    position: 'left',
                    min: 0,
                    max: 1600,
                    grid: {{ color: 'rgba(30, 45, 71, 0.65)' }},
                    ticks: {{
                        color: '#f87171',
                        includeBounds: false,
                        callback: (v, idx, ticks) => formatAxisTick(v, ticks, ' bps', false, true)
                    }},
                    title: {{ display: true, text: 'CRWV (bps)', color: '#f87171', font: {{ size: 10.5 }} }}
                }},
                yIg: {{
                    type: 'linear',
                    position: 'right',
                    min: 0,
                    max: 450,
                    grid: {{ drawOnChartArea: false }},
                    ticks: {{
                        color: '#fbbf24',
                        includeBounds: false,
                        callback: (v, idx, ticks) => formatAxisTick(v, ticks, ' bps', false, true)
                    }},
                    title: {{ display: true, text: 'ORCL / NVDA (bps)', color: '#fbbf24', font: {{ size: 10.5 }} }}
                }},
                x: {{
                    type: 'linear',
                    min: 0,
                    max: 11.5,
                    grid: {{ color: 'rgba(30, 45, 71, 0.35)' }},
                    ticks: {{
                        stepSize: 1,
                        color: '#94a3b8',
                        font: {{ size: 10 }},
                        includeBounds: false,
                        callback: (v, idx, ticks) => {{
                            const span = ticks.length > 1 ? Math.abs(ticks[ticks.length - 1].value - ticks[0].value) : 12;
                            if (Math.abs(v - Math.round(v)) < 0.05) {{
                                return monthNames2026[Math.round(v)] || '';
                            }}
                            if (span <= 4) {{
                                const mIdx = Math.floor(Math.max(0, Math.min(11, v + 1e-6)));
                                const day = Math.min(31, Math.max(1, Math.round((v - mIdx) * 30.4375) + 1));
                                return monthNames2026[mIdx] ? monthNames2026[mIdx] + ' ' + day : '';
                            }}
                            return '';
                        }}
                    }},
                    title: {{ display: true, text: '2026 Timeline (Consistent Monthly Scale)', color: '#94a3b8', font: {{ size: 10.5 }} }}
                }}
            }}
        }}
    }});

    // BLS Nonfarm Payrolls Chart (Bar + 3M Moving Average)
    const payLabels = {json.dumps(payrolls_series['labels'])};
    const payChanges = {json.dumps(payrolls_series['changes'])};
    const payAvg = {json.dumps(payrolls_series['rolling_3m'])};
    const payCanvas = document.getElementById('payrollsHistoryChart');
    payCanvas.addEventListener('dblclick', () => resetChartZoom('payrolls'));
    monitorCharts.payrolls = new Chart(payCanvas, {{
        type: 'bar',
        data: {{
            labels: payLabels,
            datasets: [
                {{
                    label: '3-Month Rolling Avg',
                    data: payAvg,
                    type: 'line',
                    borderColor: '#38bdf8',
                    backgroundColor: '#38bdf8',
                    borderWidth: 2.5,
                    pointRadius: 3,
                    tension: 0.25,
                    order: 0
                }},
                {{
                    label: 'Monthly Payroll Change (k)',
                    data: payChanges,
                    backgroundColor: payChanges.map((v) => v >= 0 ? 'rgba(16, 185, 129, 0.72)' : 'rgba(239, 68, 68, 0.85)'),
                    borderColor: payChanges.map((v) => v >= 0 ? '#10b981' : '#ef4444'),
                    borderWidth: 1,
                    borderRadius: 4,
                    order: 1
                }}
            ]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            interaction: {{
                mode: 'index',
                intersect: false
            }},
            plugins: {{
                legend: {{
                    position: 'bottom',
                    labels: {{ color: '#94a3b8', font: {{ size: 10 }}, boxWidth: 16, padding: 8 }}
                }},
                tooltip: {{
                    callbacks: {{
                        label: (ctx) => ctx.dataset.label + ': ' + (ctx.parsed.y > 0 ? '+' : '') + ctx.parsed.y + 'k'
                    }}
                }},
                zoom: makeZoomConfig({{
                    y: {{ min: -300, max: 350, minRange: 20 }}
                }})
            }},
            scales: {{
                y: {{
                    min: -200,
                    max: 250,
                    grid: {{ color: 'rgba(30, 45, 71, 0.65)' }},
                    ticks: {{
                        color: '#94a3b8',
                        includeBounds: false,
                        callback: (v, idx, ticks) => formatAxisTick(v, ticks, 'k', true, true)
                    }},
                    title: {{ display: true, text: 'MoM Job Change (Thousands)', color: '#94a3b8', font: {{ size: 10.5 }} }}
                }},
                x: {{
                    grid: {{ color: 'rgba(30, 45, 71, 0.35)' }},
                    ticks: {{ color: '#94a3b8', font: {{ size: 10 }} }}
                }}
            }}
        }}
    }});

    // Compact Hero Bust Probability Time Series (Linear Days From Cycle Peak)
    const peakParts = {json.dumps([int(p) for p in meta['cycle_peak_date'].split('-')])};
    const peakUtcMs = Date.UTC(peakParts[0], peakParts[1] - 1, peakParts[2]);
    const bustProbPts = {json.dumps(bust_prob_series['points'])};
    const bustProbThreshold = {json.dumps(bust_prob_series['threshold'])};
    const bustProbAxisMax = {bust_prob_series['axis_max']};
    const bustCanvas = document.getElementById('bustProbChart');
    bustCanvas.addEventListener('dblclick', () => resetChartZoom('bust'));
    monitorCharts.bust = new Chart(bustCanvas, {{
        type: 'line',
        data: {{
            datasets: [
                {{
                    label: '50% Inflection',
                    data: bustProbThreshold,
                    borderColor: 'rgba(148, 163, 184, 0.45)',
                    borderDash: [4, 4],
                    borderWidth: 1.5,
                    pointRadius: 0,
                    fill: false
                }},
                {{
                    label: 'Earnings-Driven Bust Probability (%)',
                    data: bustProbPts,
                    borderColor: '#f97316',
                    backgroundColor: 'rgba(249, 115, 22, 0.16)',
                    borderWidth: 3,
                    pointRadius: bustProbPts.map((_, idx) => (idx === bustProbPts.length - 1 ? 6 : 3.5)),
                    pointBackgroundColor: '#ef4444',
                    pointBorderColor: '#ffffff',
                    pointBorderWidth: 1.5,
                    tension: 0.15,
                    fill: 'origin'
                }}
            ]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            interaction: {{
                mode: 'nearest',
                intersect: false
            }},
            plugins: {{
                legend: {{ display: false }},
                tooltip: {{
                    filter: (item) => item.datasetIndex === 1,
                    callbacks: {{
                        title: (items) => items.length ? items[0].raw.label : '',
                        label: (ctx) => 'Bust Prob: ' + ctx.parsed.y + '% (Risk Index: ' + ctx.raw.score + '/100)'
                    }}
                }},
                zoom: makeZoomConfig({{
                    x: {{ min: 0, max: bustProbAxisMax, minRange: 5 }},
                    y: {{ min: 0, max: 100, minRange: 10 }}
                }})
            }},
            scales: {{
                y: {{
                    min: 0,
                    max: 75,
                    grid: {{ color: 'rgba(30, 45, 71, 0.55)' }},
                    ticks: {{
                        stepSize: 25,
                        color: '#94a3b8',
                        font: {{ size: 9.5 }},
                        includeBounds: false,
                        callback: (v, idx, ticks) => formatAxisTick(v, ticks, '%', false, true)
                    }}
                }},
                x: {{
                    type: 'linear',
                    min: 0,
                    max: bustProbAxisMax,
                    grid: {{ color: 'rgba(30, 45, 71, 0.35)' }},
                    ticks: {{
                        stepSize: 15,
                        color: '#94a3b8',
                        font: {{ size: 9.5 }},
                        includeBounds: false,
                        callback: (v) => {{
                            const d = new Date(peakUtcMs + Math.round(v) * 86400000);
                            return d.toLocaleDateString('en-US', {{ month: 'short', day: 'numeric', timeZone: 'UTC' }});
                        }}
                    }}
                }}
            }}
        }}
    }});
}});
</script>
</body>
</html>
"""


def write_monitor_outputs() -> List[Path]:
    """Generate and save the AI Bubble Monitor HTML infographic to docs and src."""
    targets = [
        (DOCS_DIR / "ai_bubble_monitor.html", "ai_bubble_burst_report.html"),
        (SRC_DIR / "ai_bubble_monitor.html", "dashboard.html"),
    ]
    written: List[Path] = []
    for path, core_href in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(generate_monitor_html(core_href=core_href))
        written.append(path)
    return written


if __name__ == "__main__":
    written = write_monitor_outputs()
    for p in written:
        print(f"Generated AI Bubble Monitor infographic: {p}")
