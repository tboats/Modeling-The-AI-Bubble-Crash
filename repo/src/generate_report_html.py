"""
Report Generator: Compiles model outputs into a rich, interactive HTML report with embedded charts and dynamic sliders.
Part of the AI Bubble Burst & Financial Transmission Project.
"""

import json
from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from labor_capex_model import LaborCapexModel
from banking_contagion_model import BankingContagionModel
from sp500_valuation_model import SP500ValuationModel
from anthropic_s1_model import AnthropicS1Model
from suite_nav import SUITE_NAV_CSS, render_monitor_callout_banner, render_suite_nav


def _build_report_html(core_href: str, docs_prefix: str) -> str:
    labor_model = LaborCapexModel()
    banking_model = BankingContagionModel()
    sp500_model = SP500ValuationModel()
    s1_model = AnthropicS1Model()

    # Compute baseline results
    labor_scenarios = labor_model.run_predefined_scenarios()
    banking_scenarios = banking_model.run_predefined_stress_levels()
    sp500_scenarios = sp500_model.run_predefined_crash_scenarios()
    s1_recon = s1_model.reconcile_s1_unit_economics()
    s1_comm = s1_model.get_commitments_summary()
    s1_scenarios = s1_model.run_predefined_s1_scenarios()
    s1_macro = s1_model.reconcile_with_macro_bubble_model(labor_model)

    occupations_data = labor_model.occupations_data["occupations"]
    debt_channels = banking_model.channels

    # Clean HTML without backslashes before dollar signs
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Bubble Burst: Macroeconomic & Financial System Simulation Report</title>
    <!-- Chart.js + Zoom Plugin CDN -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/hammerjs@2.0.8/hammer.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-zoom@2.0.1/dist/chartjs-plugin-zoom.min.js"></script>
    <style>
        :root {{
            --bg-primary: #0a0e17;
            --bg-secondary: #121826;
            --bg-card: #1a2234;
            --text-primary: #f0f4f8;
            --text-secondary: #94a3b8;
            --accent-red: #ef4444;
            --accent-orange: #f97316;
            --accent-blue: #38bdf8;
            --accent-green: #10b981;
            --accent-purple: #a855f7;
            --border-color: #2e3a52;
        }}
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
        }}
        body {{
            background-color: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.6;
            padding: 24px;
        }}
        .container {{
            max-width: 1350px;
            margin: 0 auto;
        }}
        header {{
            background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 100%);
            border: 1px solid #3730a3;
            border-radius: 16px;
            padding: 30px;
            margin-bottom: 24px;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5);
        }}
        header h1 {{
            font-size: 2.2rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            margin-bottom: 8px;
            background: linear-gradient(to right, #38bdf8, #818cf8, #c084fc);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        header p.subtitle {{
            font-size: 1.05rem;
            color: var(--text-secondary);
            max-width: 1000px;
        }}
        .meta-badges {{
            display: flex;
            gap: 10px;
            margin-top: 16px;
            flex-wrap: wrap;
        }}
        .badge {{
            padding: 5px 12px;
            border-radius: 9999px;
            font-size: 0.8rem;
            font-weight: 600;
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid var(--border-color);
        }}
        .badge.critical {{ background: rgba(239, 68, 68, 0.15); color: #fca5a5; border-color: rgba(239, 68, 68, 0.4); }}
        .badge.warning {{ background: rgba(249, 115, 22, 0.15); color: #fdba74; border-color: rgba(249, 115, 22, 0.4); }}
        .badge.info {{ background: rgba(56, 189, 248, 0.15); color: #7dd3fc; border-color: rgba(56, 189, 248, 0.4); }}

        /* TL;DR Executive Summary Box */
        .tldr-box {{
            background: linear-gradient(135deg, rgba(30, 27, 75, 0.6) 0%, rgba(15, 23, 42, 0.9) 100%);
            border: 2px solid #818cf8;
            border-radius: 14px;
            padding: 24px;
            margin-bottom: 28px;
            box-shadow: 0 4px 20px rgba(129, 140, 248, 0.15);
        }}
        .tldr-box h2 {{
            color: #a5b4fc;
            font-size: 1.35rem;
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 12px;
        }}
        .tldr-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 16px;
            margin-top: 14px;
        }}
        .tldr-item {{
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 10px;
            padding: 14px 16px;
        }}
        .tldr-item h3 {{
            font-size: 0.95rem;
            color: #38bdf8;
            margin-bottom: 6px;
        }}
        .tldr-item p {{
            font-size: 0.88rem;
            color: #cbd5e1;
            line-height: 1.45;
        }}

        /* KPI Cards Grid */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .kpi-card {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 20px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}
        .kpi-card .label {{
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--text-secondary);
            margin-bottom: 6px;
        }}
        .kpi-card .value {{
            font-size: 1.75rem;
            font-weight: 700;
            margin-bottom: 4px;
        }}
        .kpi-card .subtext {{
            font-size: 0.8rem;
            color: var(--text-secondary);
        }}
        .value.red {{ color: var(--accent-red); }}
        .value.orange {{ color: var(--accent-orange); }}
        .value.blue {{ color: var(--accent-blue); }}
        .value.purple {{ color: var(--accent-purple); }}

        /* Section Layouts */
        .section {{
            background: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 14px;
            padding: 26px;
            margin-bottom: 26px;
        }}
        .section h2 {{
            font-size: 1.45rem;
            margin-bottom: 6px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .section p.desc {{
            color: var(--text-secondary);
            margin-bottom: 20px;
            font-size: 0.95rem;
            max-width: 1050px;
        }}

        /* Sized Chart Containers to fit on screen */
        .chart-row {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(480px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }}
        @media (max-width: 768px) {{
            .chart-row {{ grid-template-columns: 1fr; }}
        }}
        .chart-container {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 16px 20px;
            position: relative;
            height: 310px; /* Constrained height */
            display: flex;
            flex-direction: column;
        }}
        .chart-container.hero-chart {{
            height: 360px; /* Hero chart slightly larger */
        }}
        .chart-container h3 {{
            font-size: 0.95rem;
            margin-bottom: 10px;
            color: #e2e8f0;
            flex-shrink: 0;
        }}
        .chart-wrapper {{
            position: relative;
            flex-grow: 1;
            width: 100%;
            height: calc(100% - 30px);
        }}

        /* Interactive Simulator Panel */
        .simulator-panel {{
            background: linear-gradient(145deg, #131b2e 0%, #171f33 100%);
            border: 2px solid #38bdf8;
            border-radius: 14px;
            padding: 22px;
            margin-bottom: 26px;
            box-shadow: 0 0 20px -5px rgba(56, 189, 248, 0.2);
        }}
        .simulator-panel h2 {{
            color: #38bdf8;
            font-size: 1.35rem;
            margin-bottom: 4px;
        }}
        .controls-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
            gap: 16px;
            margin: 18px 0;
        }}
        .control-group {{
            background: rgba(0, 0, 0, 0.25);
            padding: 12px 14px;
            border-radius: 8px;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }}
        .control-group label {{
            display: flex;
            justify-content: space-between;
            font-size: 0.85rem;
            font-weight: 600;
            margin-bottom: 8px;
        }}
        .control-group input[type="range"] {{
            width: 100%;
            height: 5px;
            background: #2e3a52;
            border-radius: 4px;
            outline: none;
            -webkit-appearance: none;
        }}
        .control-group input[type="range"]::-webkit-slider-thumb {{
            -webkit-appearance: none;
            width: 16px;
            height: 16px;
            border-radius: 50%;
            background: #38bdf8;
            cursor: pointer;
            box-shadow: 0 0 6px rgba(56, 189, 248, 0.8);
        }}

        /* Tables */
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 16px 0;
            font-size: 0.88rem;
        }}
        th, td {{
            padding: 10px 14px;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }}
        th {{
            background: rgba(255, 255, 255, 0.04);
            color: #94a3b8;
            font-weight: 600;
            text-transform: uppercase;
            font-size: 0.75rem;
            letter-spacing: 0.05em;
        }}
        tr:hover td {{
            background: rgba(255, 255, 255, 0.02);
        }}
        .align-right {{ text-align: right; }}

        .callout {{
            border-left: 4px solid var(--accent-blue);
            background: rgba(56, 189, 248, 0.08);
            padding: 14px 18px;
            border-radius: 0 8px 8px 0;
            margin: 16px 0;
        }}
        .callout.danger {{
            border-left-color: var(--accent-red);
            background: rgba(239, 68, 68, 0.08);
        }}
        .callout.success {{
            border-left-color: var(--accent-green);
            background: rgba(16, 185, 129, 0.08);
        }}
        .callout h4 {{
            margin-bottom: 4px;
            font-size: 0.95rem;
        }}
        .callout p {{
            font-size: 0.88rem;
            color: #cbd5e1;
        }}
        {SUITE_NAV_CSS}
    </style>
</head>
<body>

<div class="container">
    {render_suite_nav("core", docs_prefix=docs_prefix, core_href=core_href)}
    {render_monitor_callout_banner(docs_prefix=docs_prefix)}
    <header>
        <h1>The Anatomy of an AI Bubble Burst</h1>
        <p class="subtitle">
            A First-Principles Macroeconomic & Financial System Simulation: White-Collar Labor Displacement Limits, the $710B CapEx Payback Deficit, Banking Contagion Channels, and S&P 500 Waterfall Drawdown.
        </p>
        <div class="meta-badges">
            <span class="badge critical">Drawdown Range: -23% to -52% (Base: -40.1%)</span>
            <span class="badge warning">Big-4 Net Carrying Deficit: -$163.1B/yr</span>
            <span class="badge info">At-Risk Debt Stack: $668B</span>
            <span class="badge">Model Horizon: 2026-2028</span>
        </div>
    </header>

    <!-- TL;DR EXECUTIVE SUMMARY -->
    <div class="tldr-box">
        <h2>⚡ Executive Summary (TL;DR)</h2>
        <p style="font-size: 0.95rem; color: #cbd5e1;">
            We modeled the economic and financial shock if generative AI replacement tops out at <strong>5–10% of overall knowledge workers</strong> (~20% junior/mid-level in technical and professional services, 0% senior/partner level due to legal accountability and fiduciary liability).
        </p>
        <div class="tldr-grid">
            <div class="tldr-item">
                <h3>1. The Labor Monetization Trap</h3>
                <p>Displacing 20% of junior/mid knowledge workers yields <strong>~$221B in annual wage savings</strong>. At historical IT capture rates (18%), AI software vendors capture only <strong>~$40B/year</strong>.</p>
            </div>
            <div class="tldr-item">
                <h3>2. The CapEx Payback Deficit</h3>
                <p>Big-4 hyperscalers are spending <strong>$710B/year</strong> in 2026. Rapid 4-year GPU depreciation creates a <strong>-$163B annual carrying deficit (-23% ROIC)</strong>, forcing a violent CapEx cut.</p>
            </div>
            <div class="tldr-item">
                <h3>3. The Banking Pipeline ($668B)</h3>
                <p>Debt entered via GPU-backed loans, bank credit lines to private credit, and utility bonds. Banks absorb <strong>$43B in credit losses</strong>, contracting macro lending by <strong>$434B</strong>.</p>
            </div>
            <div class="tldr-item">
                <h3>4. S&P 500 Peak-to-Trough (-30% to -45% Likely, Base: -40.1%)</h3>
                <p>The index drops from <strong>5,750 to a base trough of 3,445</strong> (scenario corridor: 2,750 to 4,420). Semis plunge <strong>-56% to -91%</strong>, hyperscalers fall <strong>-27% to -61%</strong>, and broader 480 falls <strong>-13% to -38%</strong>.</p>
            </div>
        </div>
    </div>

    <!-- FEATURED SECTION: S&P 500 TRAJECTORY & HISTORICAL COMPARISON -->
    <div class="section">
        <h2>📉 1. Market Crash Dynamics: Probabilistic Scenario Range (-23% to -52%) vs. 2008 (-57%)</h2>
        <p class="desc">
            A single point estimate (such as -40%) conveys false precision in macroeconomic modeling. In reality, the S&P 500 drawdown is governed by a probabilistic corridor depending on CapEx retrenchment severity, multiple compression, and credit transmission. The core interquartile range lands between <strong>-30% and -45%</strong> (Base Case: <strong>-40.1%</strong>), remaining structurally shallower than 2008 (-56.8%).
        </p>

        <div class="chart-container hero-chart" style="margin-bottom: 20px;">
            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
                <h3 style="margin-bottom:0;">Historical Bubble Burst Comparison: S&P 500 Peak-to-Trough Trajectory & Scenario Corridor</h3>
                <div style="display:flex; gap:6px; flex-wrap:wrap;">
                    <button type="button" onclick="setHistZoom(0, 2, -35, 0)" style="background:rgba(56,189,248,0.14); color:#38bdf8; border:1px solid rgba(56,189,248,0.4); border-radius:6px; padding:3px 9px; font-size:0.75rem; cursor:pointer; font-weight:600;">Zoom: Mo 0–6</button>
                    <button type="button" onclick="resetHistZoom()" style="background:rgba(255,255,255,0.06); color:#cbd5e1; border:1px solid #2e3a52; border-radius:6px; padding:3px 9px; font-size:0.75rem; cursor:pointer;">Reset / Full 20M</button>
                </div>
            </div>
            <p style="font-size: 0.8rem; color: #94a3b8; margin: -2px 0 10px 0;">
                Shaded red band highlights the modeled AI bubble burst corridor from Mild (-23.1%) to Systemic (-52.2%), centered on Base (-40.1%). Drag across chart or use buttons to zoom; double-click to reset.
            </p>
            <div class="chart-wrapper">
                <canvas id="historicalComparisonChart"></canvas>
            </div>
        </div>

        <!-- SCENARIO SPECTRUM TABLE -->
        <div style="margin-top: 18px; margin-bottom: 22px; background: rgba(15, 23, 42, 0.6); border: 1px solid var(--border-color); border-radius: 8px; padding: 18px 20px;">
            <h4 style="font-size: 1.02rem; margin-bottom: 8px; color: #f8fafc;">
                🎯 Probabilistic Scenario Spectrum: Why a Range (-23% to -52%) Rather Than a Single Number
            </h4>
            <p style="font-size: 0.85rem; color: #94a3b8; margin-bottom: 14px;">
                The market's drawdown depth is determined by the severity of the CapEx pullback, valuation de-rating, and credit contagion. Our simulation models three anchor scenarios spanning from a soft landing tech correction to a systemic credit crunch:
            </p>
            <div style="overflow-x: auto;">
                <table class="data-table" style="font-size: 0.82rem;">
                    <thead>
                        <tr>
                            <th>Scenario</th>
                            <th>Likelihood</th>
                            <th class="align-right">CapEx Cut</th>
                            <th class="align-right">P/E Compression</th>
                            <th class="align-right">EPS Impairment</th>
                            <th class="align-right">S&P 500 Trough</th>
                            <th class="align-right">Peak-to-Trough</th>
                            <th>Transmission Mechanics</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><strong style="color: #38bdf8;">Mild Disillusionment (Soft Landing)</strong></td>
                            <td><span class="badge info" style="font-size: 0.72rem;">~25%</span></td>
                            <td class="align-right">-25%</td>
                            <td class="align-right">23.5x &rarr; 20.8x (-11%)</td>
                            <td class="align-right">-13.2%</td>
                            <td class="align-right"><strong>4,420</strong></td>
                            <td class="align-right" style="color: #38bdf8; font-weight: 700;">-23.1%</td>
                            <td>Hyperscalers temporarily pause incremental cluster builds to digest capacity; private credit absorbs losses cleanly; minimal bank lending spillover.</td>
                        </tr>
                        <tr style="background: rgba(239, 68, 68, 0.08);">
                            <td><strong style="color: #f87171;">Base AI Bubble Burst (CapEx Reality Trap)</strong></td>
                            <td><span class="badge warning" style="font-size: 0.72rem;">~55%</span></td>
                            <td class="align-right">-45%</td>
                            <td class="align-right">23.5x &rarr; 18.8x (-20%)</td>
                            <td class="align-right">-25.0%</td>
                            <td class="align-right"><strong>3,445</strong></td>
                            <td class="align-right" style="color: #ef4444; font-weight: 700;">-40.1%</td>
                            <td>-$163B/yr net carrying deficit triggers a 45% CapEx cut; multi-quarter semi bullwhip (-86.5%); $43B bank loss contracts $434B in lending.</td>
                        </tr>
                        <tr>
                            <td><strong style="color: #ef4444;">Systemic Liquidity Bust (Hard Landing)</strong></td>
                            <td><span class="badge critical" style="font-size: 0.72rem;">~20%</span></td>
                            <td class="align-right">-65%</td>
                            <td class="align-right">23.5x &rarr; 17.2x (-27%)</td>
                            <td class="align-right">-34.6%</td>
                            <td class="align-right"><strong>2,750</strong></td>
                            <td class="align-right" style="color: #ef4444; font-weight: 700;">-52.2%</td>
                            <td>GPU neocloud and data center insolvencies trigger private credit runs; bank credit contraction exceeds $700B; macro consumer recession.</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>

        <div class="callout danger" style="margin-top: 20px;">
            <h4>What Causes the Drop? The 4-Stage Mechanical Transmission Engine</h4>
            <p style="margin-bottom: 10px;">
                The market does not drop from a vague change in sentiment; it drops because of a <strong>mathematical collision between front-loaded hardware depreciation and back-loaded software monetization</strong>. Here is the exact mechanical chain from our simulation:
            </p>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-top: 12px;">
                <div style="background: rgba(0,0,0,0.25); padding: 12px 14px; border-radius: 8px; border-left: 3px solid #ef4444;">
                    <strong style="color: #f87171; font-size: 0.9rem;">1. The ROIC Collision (The Spark)</strong>
                    <p style="font-size: 0.82rem; color: #cbd5e1; margin-top: 4px;">
                        Big-4 hyperscalers commit $710B in 2026 CapEx, creating $203B/yr in sustaining D&A and power. But enterprise customers (displacing only junior/mid staff) generate only ~$40B/yr in AI software revenue. Facing a <strong>-23% ROIC</strong>, hyperscalers slash CapEx by 45% to halt cash burn.
                    </p>
                </div>
                <div style="background: rgba(0,0,0,0.25); padding: 12px 14px; border-radius: 8px; border-left: 3px solid #f97316;">
                    <strong style="color: #fb923c; font-size: 0.9rem;">2. Semiconductor Bullwhip (-86.5%)</strong>
                    <p style="font-size: 0.82rem; color: #cbd5e1; margin-top: 4px;">
                        When hyperscalers cut CapEx by 45%, they cancel forward chip orders to work through existing chip inventory. Chipmaker revenue drops 60%+. With 45% fixed fab and R&D costs, semiconductor operating income collapses by <strong>-75.9%</strong>, and P/E compresses from 38.5x to 21.6x.
                    </p>
                </div>
                <div style="background: rgba(0,0,0,0.25); padding: 12px 14px; border-radius: 8px; border-left: 3px solid #fbbf24;">
                    <strong style="color: #fde047; font-size: 0.9rem;">3. Hyperscaler Margin Squeeze (-46.9%)</strong>
                    <p style="font-size: 0.82rem; color: #cbd5e1; margin-top: 4px;">
                        Hyperscalers cannot unspend the $1.85T deployed over 2024–2026. Non-cash depreciation charges hit income statements, reducing operating margins by 585 bps. Cloud growth slows from 25%+ to 4%, de-rating multiples from 31x compounders down to 22x mature tech.
                    </p>
                </div>
                <div style="background: rgba(0,0,0,0.25); padding: 12px 14px; border-radius: 8px; border-left: 3px solid #38bdf8;">
                    <strong style="color: #7dd3fc; font-size: 0.9rem;">4. Macro Contagion to S&P 480 (-25.3%)</strong>
                    <p style="font-size: 0.82rem; color: #cbd5e1; margin-top: 4px;">
                        The $18T loss in tech equity wealth triggers a <strong>negative wealth effect</strong>, reducing consumer discretionary spending. Simultaneously, commercial banks absorb $43B in debt losses, shrinking broader commercial lending by <strong>$434B</strong> to protect capital ratios.
                    </p>
                </div>
            </div>
        </div>

        <div class="callout success">
            <h4>Why the AI Bubble Burst Will Not Be as Deep as the 2008 Financial Crisis (-40% vs -57%)</h4>
            <p style="margin-bottom: 8px;">
                While the investment volume in AI infrastructure ($1.85T over 3 years) is greater than subprime mortgage originations ($1.35T), four structural firewalls prevent an existential financial collapse:
            </p>
            <ul style="padding-left: 20px; font-size: 0.88rem; color: #cbd5e1; line-height: 1.5;">
                <li><strong>1. No Consumer Balance Sheet Insolvency:</strong> 2008 was fundamentally a household solvency crisis where millions of homeowners faced negative equity, default, and foreclosure, collapsing consumer spending. The AI burst is a corporate asset write-down.</li>
                <li><strong>2. Bank Capital is Far Stronger (Dodd-Frank):</strong> In 2007, global investment banks were levered 30:1 to 40:1 with negligible common equity. Today, Tier-1 Common Equity (CET1) ratios are ~12.2% with strict liquidity buffers. Bank losses of $43B–$74B represent capital depletion, not systemic insolvency.</li>
                <li><strong>3. Big Tech's Free Cash Flow Moats:</strong> Unlike 2000 dot-coms or 2008 mortgage originators, Microsoft, Alphabet, Apple, and Amazon generate hundreds of billions in non-AI high-margin cash flow (search ads, cloud IaaS, e-commerce, enterprise software), establishing a firm earnings floor.</li>
                <li><strong>4. Private Credit & Shadow Debt Absorption:</strong> A major share of GPU and data center debt is held by locked-up, long-duration private credit funds (Blackstone, Magnetar, Coatue) and institutional infrastructure equity rather than demand-deposit commercial banks.</li>
            </ul>
        </div>

        <div class="callout" style="border-left-color: #f59e0b; background: rgba(245, 158, 11, 0.08); margin-top: 16px;">
            <h4 style="color: #fbbf24;">December 2026 Reassessment Note: Why Tail Risk Shifted Deeper (-40% to -52%)</h4>
            <p style="margin-bottom: 8px;">
                While September 2026's four firewalls still argue against a 2008-style commercial bank insolvency cascade, empirical developments through <strong>December 11, 2026</strong> have weakened Firewalls 2–4 and shifted the equity drawdown skew closer to the <strong>-40% to -52.2% Systemic corridor</strong> (comparable to 2000–2002 Dot-Com's -49.1%):
            </p>
            <ul style="padding-left: 20px; font-size: 0.88rem; color: #cbd5e1; line-height: 1.5; margin-bottom: 8px;">
                <li><strong>1. Consumer Insolvency (Still Holds):</strong> No 2008-style housing/foreclosure crisis has materialized, even as November BLS payrolls turned negative (-6,000 jobs).</li>
                <li><strong>2. Bank Capital Holds, But the Fed Put Is Gone:</strong> Top U.S. banks remain well-capitalized (~12.2% CET1), yet unlike 2008's emergency cuts to zero, Fed Chair Kevin Warsh hiked +25 bps on Dec 9 to <strong>4.00%–4.25%</strong> (signaling >=2 more hikes in 2027) amid sticky 3.7% YoY November CPI. Tighter discount rates remove the monetary backstop for long-duration equities.</li>
                <li><strong>3. Big Tech FCF Moats Are Compressing:</strong> 2026 hyperscaler CapEx escalated to ~$720B–$740B and projected 2027 negative free cash flow now requires an estimated ~$450B bond issuance wave—pushing Oracle (ORCL) CDS above 400 bps (&gt;8% long bonds) and exposing $118B in Nvidia off-balance-sheet guarantees, even while core ad/XPU demand remains firm (Meta Muse, Broadcom $125B FY27 AI guide).</li>
                <li><strong>4. Private Credit Absorption Is Leaking at the Sub-IG Tier:</strong> Investment-grade vehicles still clear (e.g., Meta's $4.35B Dalton deal), but non-IG neocloud infrastructure funding has frozen: Nscale halted work on its $45B West Virginia campus, Bloomberg cut 2027–2030 neocloud CapEx forecasts by 40%–50%, CoreWeave executed a $3.0B dilutive equity/warrant raise (CDS ~1,200–1,300+ bps), and Applied Digital priced 8.500% notes.</li>
            </ul>
            <p style="margin: 0; font-size: 0.85rem; color: #94a3b8;">
                <strong>Net Takeaway:</strong> 2008-style bank failure remains low-probability, but equity multiples face simultaneous CapEx-debt crowding and Fed tightening. Track live signpost deterioration in the <a href="{docs_prefix}ai_bubble_monitor.html" style="color: #38bdf8; text-decoration: underline;">Live Bubble Crash Monitor</a>.
            </p>
        </div>
    </div>

    <!-- LIVE DYNAMIC SIMULATOR -->
    <div class="simulator-panel">
        <h2>🎛️ Interactive Scenario Stress-Testing Engine</h2>
        <p style="color: #94a3b8; font-size: 0.9rem;">
            Test custom assumptions for labor displacement, software monetization capture, hyperscaler CapEx contraction, and multiple compression.
        </p>

        <div class="controls-grid">
            <div class="control-group">
                <label>
                    <span>Junior Displacement</span>
                    <span id="dispJuniorVal" style="color: #38bdf8;">20%</span>
                </label>
                <input type="range" id="dispJuniorSlider" min="0" max="50" step="1" value="20">
            </div>

            <div class="control-group">
                <label>
                    <span>Mid-Level Displacement</span>
                    <span id="dispMidVal" style="color: #38bdf8;">10%</span>
                </label>
                <input type="range" id="dispMidSlider" min="0" max="30" step="1" value="10">
            </div>

            <div class="control-group">
                <label>
                    <span>Enterprise Software Capture</span>
                    <span id="captureVal" style="color: #38bdf8;">18%</span>
                </label>
                <input type="range" id="captureSlider" min="5" max="40" step="1" value="18">
            </div>

            <div class="control-group">
                <label>
                    <span>Hyperscaler CapEx Cut</span>
                    <span id="capexCutVal" style="color: #ef4444;">45%</span>
                </label>
                <input type="range" id="capexCutSlider" min="0" max="80" step="5" value="45">
            </div>

            <div class="control-group">
                <label>
                    <span>Multiple De-Rating Severity</span>
                    <span id="derateVal" style="color: #f97316;">75%</span>
                </label>
                <input type="range" id="derateSlider" min="0" max="100" step="5" value="75">
            </div>
        </div>

        <!-- Dynamic Simulator KPIs -->
        <div class="kpi-grid" style="margin-bottom: 0;">
            <div class="kpi-card" style="background: rgba(0,0,0,0.3);">
                <div class="label">Gross Labor Wage Savings</div>
                <div class="value blue" id="simWageSavings">$203.4B</div>
                <div class="subtext" id="simDisplacedHeadcount">2.34M workers displaced</div>
            </div>
            <div class="kpi-card" style="background: rgba(0,0,0,0.3);">
                <div class="label">Addressable Software Revenue</div>
                <div class="value purple" id="simSoftwareRev">$36.6B</div>
                <div class="subtext">From white-collar corporate budgets</div>
            </div>
            <div class="kpi-card" style="background: rgba(0,0,0,0.3);">
                <div class="label">Big-4 Net Carrying Deficit</div>
                <div class="value red" id="simNetDeficit">-$166.3B</div>
                <div class="subtext">Annual D&A + Power vs. Software Capture</div>
            </div>
            <div class="kpi-card" style="background: rgba(0,0,0,0.3);">
                <div class="label">S&P 500 Stressed Price Level</div>
                <div class="value orange" id="simIndexLevel">3,445</div>
                <div class="subtext" id="simDrawdownPct" style="color: var(--accent-red); font-weight: bold;">-40.1% Drawdown</div>
            </div>
        </div>
    </div>

    <!-- SECTION 2: FOUNDATIONAL MODEL ASSUMPTIONS & FINANCIAL CONCEPTS -->
    <div class="section">
        <h2>📐 2. Foundational Model Assumptions & Key Financial Concepts</h2>
        <p class="desc">
            All calculations in this report are grounded in empirical datasets (BLS occupational employment, hyperscaler 10-K filings, debt facility schedules, and S&P 500 cohort concentration). Below are the explicit parameters and boundary conditions that drive the simulation.
        </p>

        <!-- ASSUMPTIONS GRID -->
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; margin: 20px 0;">
            <!-- Pillar 1 -->
            <div style="background: rgba(15, 23, 42, 0.6); border: 1px solid var(--border-color); border-radius: 8px; padding: 18px;">
                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 10px;">
                    <span style="font-size: 1.2rem;">💼</span>
                    <strong style="color: #38bdf8; font-size: 0.95rem;">1. Labor & Automation Boundaries</strong>
                </div>
                <ul style="font-size: 0.82rem; color: #cbd5e1; padding-left: 18px; line-height: 1.55;">
                    <li><strong>Universe:</strong> 18.0M workers across 7 BLS categories (Software, Legal, Finance, Customer Ops, Creative, Consulting, Admin).</li>
                    <li><strong>Wage Tiers:</strong> Junior (40%, $92k avg), Mid-level (35%, $138k avg), Senior/Exec (25%, $210k avg).</li>
                    <li><strong>Displacement Ceiling:</strong> Junior (20%), Mid (10%), Senior (0–1%). Seniors are legally shielded by fiduciary liability, regulatory licensure, and signing authority.</li>
                    <li><strong>Monetization Capture:</strong> AI software vendors capture 18% of gross corporate wage savings (based on historical enterprise SaaS budget capture norms).</li>
                </ul>
            </div>

            <!-- Pillar 2 -->
            <div style="background: rgba(15, 23, 42, 0.6); border: 1px solid var(--border-color); border-radius: 8px; padding: 18px;">
                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 10px;">
                    <span style="font-size: 1.2rem;">🖥️</span>
                    <strong style="color: #fb923c; font-size: 0.95rem;">2. Hyperscaler CapEx & Infrastructure</strong>
                </div>
                <ul style="font-size: 0.82rem; color: #cbd5e1; padding-left: 18px; line-height: 1.55;">
                    <li><strong>Big-4 CapEx:</strong> Microsoft, Alphabet, Amazon, Meta deploy $710B in 2026 ($1.85T cumulatively over 2024–2026).</li>
                    <li><strong>Depreciation Schedules:</strong> AI chips straight-line depreciated over 4 years (25%/yr); data center facilities over 15–20 years.</li>
                    <li><strong>Sustaining Burden:</strong> 28.6% of CapEx/year ($202.9B in 2026) required for hardware D&A, high-voltage grid PPAs, and liquid cooling opex.</li>
                    <li><strong>CapEx Retrenchment:</strong> Slashed by 25% (Mild), 45% (Base), or 65% (Systemic) once negative carrying deficits become unsustainable.</li>
                </ul>
            </div>

            <!-- Pillar 3 -->
            <div style="background: rgba(15, 23, 42, 0.6); border: 1px solid var(--border-color); border-radius: 8px; padding: 18px;">
                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 10px;">
                    <span style="font-size: 1.2rem;">🏦</span>
                    <strong style="color: #a855f7; font-size: 0.95rem;">3. Debt Stack & Banking Exposure</strong>
                </div>
                <ul style="font-size: 0.82rem; color: #cbd5e1; padding-left: 18px; line-height: 1.55;">
                    <li><strong>At-Risk Stack:</strong> $668B across GPU DDTLs ($68B), private credit sub lines ($220B), bank warehouses ($55B), CMBS ($145B), and utility bonds ($180B).</li>
                    <li><strong>Top-5 US Bank Exposure:</strong> $343B held across JPM, BofA, Citi, Wells Fargo, Goldman Sachs.</li>
                    <li><strong>Loss-Given-Default:</strong> 35% on GPU loans (secondary hardware liquidation discount), 25% on warehouses, 20% on CMBS.</li>
                    <li><strong>Credit Contraction:</strong> $43.2B bank capital loss forces a 10x risk-weighted deleveraging, withdrawing $434B in broader commercial lending.</li>
                </ul>
            </div>

            <!-- Pillar 4 -->
            <div style="background: rgba(15, 23, 42, 0.6); border: 1px solid var(--border-color); border-radius: 8px; padding: 18px;">
                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 10px;">
                    <span style="font-size: 1.2rem;">📈</span>
                    <strong style="color: #f87171; font-size: 0.95rem;">4. Equity Market & Valuation Baseline</strong>
                </div>
                <ul style="font-size: 0.82rem; color: #cbd5e1; padding-left: 18px; line-height: 1.55;">
                    <li><strong>S&P 500 Baseline:</strong> Level 5,750; forward EPS $245.00; aggregate forward P/E 23.5x.</li>
                    <li><strong>4 Cohorts:</strong> Silicon/Semis (14% weight, 38.5x P/E), Hyperscalers (25% weight, 31x P/E), Power/REITs (4.5% weight, 27x P/E), Broader 480 (56.5% weight, 18.5x P/E).</li>
                    <li><strong>Operating Leverage:</strong> Silicon has a 1.35x revenue-to-capex beta and 1.25x EPS amplification due to 45% fixed fab/R&D costs.</li>
                    <li><strong>Macro Wealth Drag:</strong> Tech equity losses ($18T) reduce broader corporate and discretionary demand by 8–14%.</li>
                </ul>
            </div>
        </div>

        <!-- EXPLANATORY PRIMER: WHAT IS MULTIPLE DE-RATING? -->
        <div class="callout" style="border-left-color: #38bdf8; background: rgba(56, 189, 248, 0.08); margin-top: 16px;">
            <h4 style="color: #38bdf8; font-size: 1.05rem; display: flex; align-items: center; gap: 8px;">
                💡 Financial Primer: What Does "Multiple De-Rating" Mean?
            </h4>
            <p style="font-size: 0.88rem; color: #cbd5e1; margin-top: 6px; line-height: 1.55;">
                A <strong>valuation multiple</strong> (most commonly the <strong>Price-to-Earnings or P/E ratio</strong>) is the price investors are willing to pay today for every <strong>$1.00 of earnings</strong> a company generates. If a semiconductor company earns $10.00 per share and trades at $385.00, its multiple is <strong>38.5x</strong>. Investors pay high multiples when they expect explosive, uninterrupted multi-year compounding.
            </p>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; margin-top: 12px;">
                <div style="background: rgba(0,0,0,0.25); padding: 12px 14px; border-radius: 6px;">
                    <strong style="color: #7dd3fc; font-size: 0.88rem;">1. What is "De-Rating"?</strong>
                    <p style="font-size: 0.82rem; color: #cbd5e1; margin-top: 4px;">
                        <strong>De-rating (or multiple compression)</strong> occurs when the market re-evaluates a stock and decides to pay a lower multiple for those same earnings (e.g., cutting the multiple from 38.5x down to 21.6x). Even if earnings didn't drop a single penny, the stock price would fall from $385.00 to $216.00 (-43.9%) simply because the market is no longer willing to pay a premium valuation.
                    </p>
                </div>
                <div style="background: rgba(0,0,0,0.25); padding: 12px 14px; border-radius: 6px;">
                    <strong style="color: #7dd3fc; font-size: 0.88rem;">2. Why Does De-Rating Happen in a Bubble Burst?</strong>
                    <p style="font-size: 0.82rem; color: #cbd5e1; margin-top: 4px;">
                        When growth decelerates and hyperscalers freeze orders, the company loses its "exponential tech compounder" status and is re-classified as a "cyclical, capital-intensive manufacturing business." Investors demand higher earnings yields, and the premium multiple evaporates.
                    </p>
                </div>
                <div style="background: rgba(0,0,0,0.25); padding: 12px 14px; border-radius: 6px;">
                    <strong style="color: #f87171; font-size: 0.88rem;">3. The "Double Whammy" of Market Crashes</strong>
                    <p style="font-size: 0.82rem; color: #cbd5e1; margin-top: 4px;">
                        Stock price is fundamentally: <code>Price = EPS × (P/E)</code>. In a bubble burst, investors get hit by both barrels simultaneously:
                        <strong>(1) Earnings collapse</strong> by -75.9% (to $2.41), and <strong>(2) the multiple de-rates</strong> from 38.5x to 21.6x. The resulting price is <code>$2.41 × 21.6x = $52.06</code>—a devastating <strong>-86.5% peak-to-trough collapse</strong>.
                    </p>
                </div>
            </div>
        </div>
    </div>

    <!-- SECTION 3: S&P 500 COHORT DRAWDOWN -->
    <div class="section">
        <h2>📊 3. S&P 500 Waterfall Drawdown: Cohort Breakdown</h2>
        <p class="desc">
            With the top 10 concentrated constituents representing ~38% of the S&P 500, a CapEx contraction creates a four-stage drawdown.
        </p>

        <div class="chart-row">
            <div class="chart-container">
                <h3>S&P 500 Cohort Drawdowns in Base Bubble Burst</h3>
                <div class="chart-wrapper">
                    <canvas id="cohortDrawdownChart"></canvas>
                </div>
            </div>
            <div class="chart-container">
                <h3>CapEx Carrying Burden vs. Addressable Software Revenue</h3>
                <div class="chart-wrapper">
                    <canvas id="capexDeficitChart"></canvas>
                </div>
            </div>
        </div>

        <!-- Cohort Table -->
        <table>
            <thead>
                <tr>
                    <th>Cohort</th>
                    <th class="align-right">Weight</th>
                    <th>Key Constituents</th>
                    <th class="align-right">Base P/E</th>
                    <th class="align-right">Stressed P/E</th>
                    <th class="align-right">EPS Impact</th>
                    <th class="align-right">Price Return</th>
                    <th class="align-right">Index Drag</th>
                </tr>
            </thead>
            <tbody>
                {"".join(f'''<tr>
                    <td><strong>{c["name"]}</strong></td>
                    <td class="align-right">{c["index_weight"]:.1%}</td>
                    <td>{", ".join(c["key_constituents"][:4])}</td>
                    <td class="align-right">{c["base_forward_pe"]:.1f}x</td>
                    <td class="align-right">{c["stressed_forward_pe"]:.1f}x</td>
                    <td class="align-right" style="color: var(--accent-red);">{c["eps_impairment_pct"]:.1%}</td>
                    <td class="align-right" style="color: var(--accent-red); font-weight: bold;">{c["price_change_pct"]:.1%}</td>
                    <td class="align-right" style="color: var(--accent-red);">{c["index_drawdown_contribution_pct"]:.1%}</td>
                </tr>''' for c in sp500_scenarios["base_bubble_burst"]["cohort_breakdown"])}
                <tr style="background: rgba(239, 68, 68, 0.1); font-weight: bold;">
                    <td><strong>S&P 500 INDEX TOTAL</strong></td>
                    <td class="align-right">100.0%</td>
                    <td>S&P 500 Aggregate</td>
                    <td class="align-right">23.5x</td>
                    <td class="align-right">{sp500_scenarios["base_bubble_burst"]["index_summary"]["stressed_aggregate_pe"]}x</td>
                    <td class="align-right" style="color: var(--accent-red);">{sp500_scenarios["base_bubble_burst"]["index_summary"]["aggregate_eps_growth_pct"]:.1%}</td>
                    <td class="align-right" style="color: var(--accent-red); font-size: 1.05rem;">{sp500_scenarios["base_bubble_burst"]["index_summary"]["peak_to_trough_drawdown_pct"]:.1%}</td>
                    <td class="align-right" style="color: var(--accent-red); font-size: 1.05rem;">-40.1%</td>
                </tr>
            </tbody>
        </table>

        <!-- Mathematical Derivation: Variables First, Then Numbers -->
        <div class="callout" style="border-left-color: #a855f7; background: rgba(168, 85, 247, 0.08); margin-top: 24px;">
            <h4 style="color: #c084fc; font-size: 1.05rem;">Mathematical Derivation: Variables First, Then Numerical Substitution</h4>
            <p style="margin-bottom: 12px; font-size: 0.9rem;">
                The aggregate index drawdown is not an arbitrary estimate. It is derived algebraically from the weighted constituent price returns, driven by earnings per share (EPS) contractions and valuation multiple (P/E) de-ratings:
            </p>

            <div style="background: rgba(0,0,0,0.3); padding: 14px 18px; border-radius: 8px; font-family: monospace; font-size: 0.92rem; color: #f0f4f8; line-height: 1.6; margin-bottom: 14px;">
                <strong>1. Cohort Price Return Equation:</strong><br>
                &Delta;P<sub>c</sub> = (1 + &Delta;EPS<sub>c</sub>) &times; [ (P/E)<sub>c,stressed</sub> / (P/E)<sub>c,base</sub> ] - 1<br><br>
                <strong>2. Aggregate S&P 500 Index Drawdown:</strong><br>
                &Delta;P<sub>index</sub> = &sum;<sub>c=1..4</sub> [ w<sub>c</sub> &times; &Delta;P<sub>c</sub> ]<br>
                &Delta;P<sub>index</sub> = &sum;<sub>c=1..4</sub> [ w<sub>c</sub> &times; ( (1 + &Delta;EPS<sub>c</sub>) &times; [ (P/E)<sub>c,stressed</sub> / (P/E)<sub>c,base</sub> ] - 1 ) ]
            </div>

            <p style="font-size: 0.88rem; color: #94a3b8; margin-bottom: 8px;"><strong>Variable Definitions:</strong></p>
            <ul style="font-size: 0.85rem; color: #cbd5e1; padding-left: 20px; line-height: 1.5; margin-bottom: 14px;">
                <li><strong>w<sub>c</sub></strong>: Index weighting of cohort <em>c</em> (where &sum; w<sub>c</sub> = 100%).</li>
                <li><strong>&Delta;EPS<sub>c</sub></strong>: Percentage change in cohort earnings per share under the CapEx shock.</li>
                <li><strong>(P/E)<sub>c,base</sub></strong>: Starting forward multiple at the peak of the bubble.</li>
                <li><strong>(P/E)<sub>c,stressed</sub></strong>: De-rated forward multiple at cyclical trough valuation.</li>
                <li><strong>&Delta;P<sub>c</sub></strong>: Net percentage price return of cohort <em>c</em>.</li>
            </ul>

            <p style="font-size: 0.88rem; color: #94a3b8; margin-bottom: 8px;"><strong>Step-by-Step Parameter Substitution (Base Scenario: 45% CapEx Cut):</strong></p>
            <div style="background: rgba(0,0,0,0.3); padding: 14px 18px; border-radius: 8px; font-family: monospace; font-size: 0.88rem; color: #f0f4f8; line-height: 1.6;">
                &bull; <strong>Cohort 1 (Silicon Enablers):</strong> w<sub>1</sub> = 0.140, &Delta;EPS<sub>1</sub> = -75.9%, P/E: 38.5x &rarr; 21.6x<br>
                &nbsp;&nbsp;&Delta;P<sub>1</sub> = (1 - 0.759) &times; (21.6 / 38.5) - 1 = 0.241 &times; 0.561 - 1 = <strong>-86.5%</strong><br>
                &nbsp;&nbsp;Index Contribution: 0.140 &times; -0.865 = <strong>-12.11%</strong><br><br>

                &bull; <strong>Cohort 2 (Hyperscalers):</strong> w<sub>2</sub> = 0.250, &Delta;EPS<sub>2</sub> = -25.2%, P/E: 31.0x &rarr; 22.0x<br>
                &nbsp;&nbsp;&Delta;P<sub>2</sub> = (1 - 0.252) &times; (22.0 / 31.0) - 1 = 0.748 &times; 0.710 - 1 = <strong>-46.9%</strong><br>
                &nbsp;&nbsp;Index Contribution: 0.250 &times; -0.469 = <strong>-11.73%</strong><br><br>

                &bull; <strong>Cohort 3 (Power & Utilities):</strong> w<sub>3</sub> = 0.045, &Delta;EPS<sub>3</sub> = -15.8%, P/E: 27.0x &rarr; 18.4x<br>
                &nbsp;&nbsp;&Delta;P<sub>3</sub> = (1 - 0.158) &times; (18.4 / 27.0) - 1 = 0.842 &times; 0.681 - 1 = <strong>-42.7%</strong><br>
                &nbsp;&nbsp;Index Contribution: 0.045 &times; -0.427 = <strong>-1.92%</strong><br><br>

                &bull; <strong>Cohort 4 (Broader S&P 480):</strong> w<sub>4</sub> = 0.565, &Delta;EPS<sub>4</sub> = -13.0%, P/E: 18.5x &rarr; 15.9x<br>
                &nbsp;&nbsp;&Delta;P<sub>4</sub> = (1 - 0.130) &times; (15.9 / 18.5) - 1 = 0.870 &times; 0.859 - 1 = <strong>-25.3%</strong><br>
                &nbsp;&nbsp;Index Contribution: 0.565 &times; -0.253 = <strong>-14.29%</strong><br><br>

                ─────────────────────────────────────────────────────────────<br>
                <strong>&Delta;P<sub>index</sub> = (-12.11%) + (-11.73%) + (-1.92%) + (-14.29%) = -40.05% &approx; -40.1%</strong><br>
                <strong>Stressed Index Level = P<sub>base</sub> &times; (1 + &Delta;P<sub>index</sub>) = 5,750 &times; (1 - 0.4005) = 3,447 (Model output: 3,445)</strong>
            </div>
        </div>
    </div>

    <!-- SECTION 4: THE LABOR & CAPEX MISMATCH -->
    <div class="section">
        <h2>💼 4. Labor Demographics vs. CapEx Payback Math</h2>
        <p class="desc">
            Senior software architects, trial attorneys, and audit partners cannot be automated due to legal liability and client trust. Constraining displacement to junior and mid-level roles severely limits the total wage pool captured.
        </p>

        <div class="chart-row">
            <div class="chart-container">
                <h3>Annual Wage Savings by Occupation ($ Billions)</h3>
                <div class="chart-wrapper">
                    <canvas id="occupationSavingsChart"></canvas>
                </div>
            </div>
            <div class="chart-container">
                <h3>At-Risk Debt Stack by Transmission Channel ($668B Total)</h3>
                <div class="chart-wrapper">
                    <canvas id="debtStackChart"></canvas>
                </div>
            </div>
        </div>

        <!-- Occupation Table -->
        <table>
            <thead>
                <tr>
                    <th>Occupation Category</th>
                    <th>BLS Code</th>
                    <th class="align-right">Headcount</th>
                    <th class="align-right">Junior Comp</th>
                    <th class="align-right">Mid Comp</th>
                    <th class="align-right">Senior Comp</th>
                    <th class="align-right">Base Wage Savings</th>
                </tr>
            </thead>
            <tbody>
                {"".join(f'''<tr>
                    <td><strong>{occ["title"]}</strong></td>
                    <td>{", ".join(occ["bls_codes"])}</td>
                    <td class="align-right">{occ["total_headcount"]:,}</td>
                    <td class="align-right">${occ["tiers"]["junior"]["fully_loaded_cost"]:,}</td>
                    <td class="align-right">${occ["tiers"]["mid"]["fully_loaded_cost"]:,}</td>
                    <td class="align-right">${occ["tiers"]["senior"]["fully_loaded_cost"]:,}</td>
                    <td class="align-right">${labor_scenarios["user_moderate_knowledge"]["gross_wage_savings"] * 0.15:,.0f}</td>
                </tr>''' for occ in occupations_data)}
            </tbody>
        </table>
    </div>

    <!-- SECTION 5: THE BANKING & DEBT TRANSMISSION -->
    <div class="section">
        <h2>🏦 5. The Banking Nexus: How AI Debt Infiltrated Commercial Banks</h2>
        <p class="desc">
            Debt entered the financial system across five distinct channels. Major banks (JPMorgan, Goldman Sachs, Citi) hold direct bridge loans, extend subscription credit facilities to private credit managers, and hold data center CMBS.
        </p>

        <div class="chart-row">
            <div class="chart-container">
                <h3>Commercial Bank CET1 Capital Depletion by Stress Level</h3>
                <div class="chart-wrapper">
                    <canvas id="bankStressChart"></canvas>
                </div>
            </div>
            <div class="chart-container" style="display: flex; flex-direction: column; justify-content: center; background: rgba(0,0,0,0.2);">
                <h3 style="color: #38bdf8;">Credit Contraction Multiplier Mechanism</h3>
                <p style="font-size: 0.88rem; color: #cbd5e1; line-height: 1.5;">
                    When commercial banks absorb <strong>$43.4B in net credit losses</strong>, regulatory capital buffers require them to reduce risk-weighted assets. At a 10x contraction multiplier:
                </p>
                <div style="font-size: 1.6rem; font-weight: bold; color: #ef4444; margin: 10px 0;">
                    -$434 Billion Credit Contraction
                </div>
                <p style="font-size: 0.8rem; color: #94a3b8;">
                    Banks restrict general business and commercial credit lines, transmitting tech-sector distress into broader macroeconomic recession.
                </p>
            </div>
        </div>

        <!-- Debt Channels Table -->
        <table>
            <thead>
                <tr>
                    <th>Channel</th>
                    <th class="align-right">Total Debt</th>
                    <th>Collateral / Instrument</th>
                    <th>Direct Lenders</th>
                    <th class="align-right">Bank Share</th>
                    <th class="align-right">Base Bank Loss</th>
                </tr>
            </thead>
            <tbody>
                {"".join(f'''<tr>
                    <td><strong>{ch["name"]}</strong></td>
                    <td class="align-right">${ch["total_principal"] / 1e9:.1f}B</td>
                    <td>{ch.get("collateral_type", ch.get("description", "Corporate Credit"))[:45]}...</td>
                    <td>{", ".join(ch.get("senior_lenders", ch.get("lending_banks", ["Commercial Banks", "Private Credit"]))[:2])}</td>
                    <td class="align-right">{ch["bank_direct_exposure_share"]:.0%}</td>
                    <td class="align-right">${banking_scenarios["base_bubble_burst"]["channel_losses"][k]["bank_direct_loss"] / 1e9:.2f}B</td>
                </tr>''' for k, ch in debt_channels.items())}
            </tbody>
        </table>
    </div>

    <!-- SECTION 6: ANTHROPIC S-1 CASE STUDY & TAKE-OR-PAY WATERFALL -->
    <div class="section">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 6px;">
            <h2 style="margin-bottom: 0;">🔬 6. Frontier Lab Micro-Foundations: The Anthropic S-1 (<code>ANT</code>) &amp; The $688.6B Compute Guillotine</h2>
            <a href="anthropic_s1_evaluation.html" style="color: #38bdf8; text-decoration: none; font-weight: 600; font-size: 0.85rem; padding: 6px 12px; border-radius: 8px; background: rgba(56, 189, 248, 0.1); border: 1px solid rgba(56, 189, 248, 0.3);">Open Standalone Anthropic S-1 Interactive Report &rarr;</a>
        </div>
        <p class="desc">
            On October 26, 2026, <strong>Anthropic, PBC</strong> filed its Form S-1 registration statement (Nasdaq: <code>ANT</code>), revealing <strong>$16.29B in H1 2026 revenue</strong> ($46.22B Q2 annualized run-rate), <strong>~900% Net Revenue Retention</strong>, and a <strong>$131.7B liquid cash fortress</strong>. However, stripping away GAAP distortions reveals how hyperscalers have transferred hundreds of billions of dollars in hardware depreciation risk onto Anthropic via non-cancelable <strong>take-or-pay compute contracts ($587.0B baseline; $688.6B including Q3/Oct 2026 subsequent events)</strong>.
        </p>

        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="label">H1 2026 Revenue (Q2 Run-Rate)</div>
                <div class="value blue">$16.29B</div>
                <div class="subtext">$11.56B in Q2 alone ($46.2B annualized)</div>
            </div>
            <div class="kpi-card">
                <div class="label">Accounting vs. True Compute Margin</div>
                <div class="value orange">85.4% &rarr; 45.1%</div>
                <div class="subtext">$9.74B pre-training R&amp;D excluded from COGS</div>
            </div>
            <div class="kpi-card">
                <div class="label">Pre-IPO Liquid Cash Fortress</div>
                <div class="value purple">$131.7B</div>
                <div class="subtext">$112.4B cash + $19.3B marketable securities</div>
            </div>
            <div class="kpi-card">
                <div class="label">Total Take-or-Pay &amp; Lease Commitments</div>
                <div class="value red">$688.6B</div>
                <div class="subtext">$587.0B as of June 30 + subsequent events</div>
            </div>
        </div>

        <div class="chart-row">
            <div class="chart-container">
                <h3>Anthropic Liquidity Trajectory (2026–2030) vs. Mandatory Compute Outflow ($B)</h3>
                <div class="chart-wrapper">
                    <canvas id="anthropicCashChart"></canvas>
                </div>
            </div>
            <div class="chart-container">
                <h3>Counterparty Breakdown of $688.6B Take-or-Pay &amp; Lease Commitments ($B)</h3>
                <div class="chart-wrapper">
                    <canvas id="anthropicCommitmentsChart"></canvas>
                </div>
            </div>
        </div>

        <div class="callout danger">
            <h4>Reconciling Anthropic's S-1 with the Macro Hyperscaler Payback Deficit</h4>
            <p style="margin-bottom: 8px;">
                At first glance, Anthropic's $46.22B Q2 annualized revenue run-rate appears to challenge our macro software revenue ceiling ($39.9B Base Case; $72.6B Aggressive Case). In reality, the S-1 <strong>proves our exact transmission mechanism</strong> across three structural dimensions:
            </p>
            <ul style="padding-left: 20px; font-size: 0.88rem; color: #cbd5e1; line-height: 1.55;">
                <li><strong>1. The Accounting Margin Illusion (85.4% vs. 45.1%):</strong> Anthropic books only direct inference ($2.38B) in Cost of Revenue while classifying $9.74B of pre-training and research compute inside R&amp;D. Because frontier model weights become obsolete in 9–15 months, pre-training is recurring maintenance COGS. Including total compute ($8.95B in H1 2026), true compute-adjusted gross margin is <strong>45.1%</strong>—and another <strong>23.4% of revenue ($3.81B)</strong> is paid out in Sales &amp; Marketing (heavily cloud marketplace commissions on the 48% of revenue routed through AWS, Google Cloud, and Azure).</li>
                <li><strong>2. Off-Balance-Sheet Risk Transfer ($86B/yr by 2028 = 42.4% of Big-4 Carrying Burden):</strong> Why did Amazon, Google, and Microsoft fund Anthropic's $131.7B cash pile? Because they immediately locked Anthropic into <strong>$688.6B of non-cancelable take-or-pay cloud and TPU/GPU leases</strong>. By 2028, Anthropic's scheduled compute outflow (~$86B/yr) absorbs <strong>42.4% of the Big-4 hyperscalers' entire 2026 annual carrying cost ($202.9B/yr)</strong>—effectively shifting hardware utilization risk from hyperscaler income statements onto Anthropic's cash reserve.</li>
                <li><strong>3. Variable Token Revenue vs. Fixed 7-to-20 Year Leases:</strong> 80% of Anthropic's revenue ($13.06B in H1) is variable pay-per-token API consumption with zero multi-year floor, whereas its $688.6B infrastructure obligations are contractually fixed <em>"regardless of actual usage."</em></li>
            </ul>
        </div>

        <!-- Anthropic S-1 Scenario Waterfall Table -->
        <h3 style="font-size: 1.05rem; margin: 18px 0 8px 0; color: #f8fafc;">Anthropic Post-IPO Financial &amp; Valuation Scenarios (2026–2030 Waterfall)</h3>
        <table>
            <thead>
                <tr>
                    <th>Scenario (Probability)</th>
                    <th class="align-right">2028E Revenue</th>
                    <th class="align-right">2028E Compute Outflow</th>
                    <th class="align-right">2026–30 Deadweight Compute</th>
                    <th class="align-right">2029E Cash Reserve</th>
                    <th class="align-right">2028E Implied Market Cap</th>
                    <th class="align-right">Return vs. $1.5T IPO</th>
                    <th>Solvency &amp; Operational Verdict</th>
                </tr>
            </thead>
            <tbody>
                {"".join(f'''<tr>
                    <td><strong>{sc["label"]} ({sc["probability"]:.0%})</strong></td>
                    <td class="align-right">${sc["summary_metrics"]["revenue_2028_billions"]:.1f}B</td>
                    <td class="align-right">${[r for r in sc["annual_projections"] if r["year"] == "2028"][0]["actual_compute_outflow_billions"]:.1f}B</td>
                    <td class="align-right" style="color: var(--accent-orange);">${sc["summary_metrics"]["cumulative_deadweight_compute_2026_2030_billions"]:.1f}B</td>
                    <td class="align-right" style="color: var(--accent-blue); font-weight: bold;">${sc["summary_metrics"]["ending_liquidity_2029_billions"]:.1f}B</td>
                    <td class="align-right"><strong>${sc["summary_metrics"]["implied_2028_market_cap_billions"]:.1f}B</strong></td>
                    <td class="align-right" style="color: {"#10b981" if sc["summary_metrics"]["implied_return_vs_1_5t_ipo_pct"] >= 0 else "#ef4444"}; font-weight: bold;">{sc["summary_metrics"]["implied_return_vs_1_5t_ipo_pct"]:+.1%}</td>
                    <td>{sc["summary_metrics"]["solvency_status"]}</td>
                </tr>''' for sc in s1_scenarios["scenarios"].values())}
            </tbody>
        </table>
    </div>

    <!-- SECTION 7: SUBPRIME VS AI BUBBLE COMPARISON -->
    <div class="section">
        <h2>⚖️ 7. Comparative Matrix: 2008 Subprime Mortgage Crisis vs. 2026 AI Bubble</h2>
        <table>
            <thead>
                <tr>
                    <th>Dimension</th>
                    <th>2008 Subprime Mortgage Crisis</th>
                    <th>2026 AI Infrastructure Bubble</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><strong>Total Capital Inflow</strong></td>
                    <td>~$1.35 Trillion in subprime originations (2004–2007)</td>
                    <td>~$1.85 Trillion in cumulative CapEx (2024–2026)</td>
                </tr>
                <tr>
                    <td><strong>Primary Collateral</strong></td>
                    <td>Residential homes (slow physical depreciation, cyclical value)</td>
                    <td>Specialized GPUs & TPUs (3–4 year rapid technological obsolescence)</td>
                </tr>
                <tr>
                    <td><strong>Financial Transmission</strong></td>
                    <td>Private-label MBS, CDOs, CDS held directly on bank balance sheets</td>
                    <td>Private credit DDTLs, bank subscription lines, data center CMBS, utility bonds</td>
                </tr>
                <tr>
                    <td><strong>Initial Funding Source</strong></td>
                    <td>30:1 levered investment bank repo and SIVs</td>
                    <td>Hyperscaler operating cash flows shifting to debt and SPVs</td>
                </tr>
                <tr>
                    <td><strong>Systemic Endpoint</strong></td>
                    <td>Banking solvency crisis (Lehman Brothers, Bear Stearns, AIG bailout)</td>
                    <td>Severe tech multiple compression, negative ROIC write-downs, bank credit contraction</td>
                </tr>
                <tr>
                    <td><strong>S&P 500 Drawdown</strong></td>
                    <td>-56.8% (October 2007 to March 2009)</td>
                    <td>-40.1% base case (-52.2% in systemic liquidity bust)</td>
                </tr>
            </tbody>
        </table>
    </div>
</div>

<script>
    // Embedded Model Data for Dynamic Simulator
    const baselineData = {{
        headcountTotal: 18000000,
        baseIndexLevel: 5750,
        baseIndexEPS: 245.0,
        big4CapexBase: 710000000000,
        carryingRatio: 0.2858
    }};

    // Simulator interactive updates
    function updateSimulation() {{
        const dispJunior = parseFloat(document.getElementById('dispJuniorSlider').value) / 100;
        const dispMid = parseFloat(document.getElementById('dispMidSlider').value) / 100;
        const captureRatio = parseFloat(document.getElementById('captureSlider').value) / 100;
        const capexCut = parseFloat(document.getElementById('capexCutSlider').value) / 100;
        const derateSev = parseFloat(document.getElementById('derateSlider').value) / 100;

        document.getElementById('dispJuniorVal').innerText = (dispJunior * 100).toFixed(0) + '%';
        document.getElementById('dispMidVal').innerText = (dispMid * 100).toFixed(0) + '%';
        document.getElementById('captureVal').innerText = (captureRatio * 100).toFixed(0) + '%';
        document.getElementById('capexCutVal').innerText = (capexCut * 100).toFixed(0) + '%';
        document.getElementById('derateVal').innerText = (derateSev * 100).toFixed(0) + '%';

        const juniorSavings = 7200000 * dispJunior * 92000;
        const midSavings = 6300000 * dispMid * 138000;
        const seniorSavings = 4500000 * 0.01 * 210000;
        const totalSavings = juniorSavings + midSavings + seniorSavings;
        const totalDisplaced = (7200000 * dispJunior) + (6300000 * dispMid) + (4500000 * 0.01);

        const softwareRev = totalSavings * captureRatio;
        const carryingCost = baselineData.big4CapexBase * baselineData.carryingRatio;
        const netDeficit = softwareRev - carryingCost;

        document.getElementById('simWageSavings').innerText = '$' + (totalSavings / 1e9).toFixed(1) + 'B';
        document.getElementById('simDisplacedHeadcount').innerText = (totalDisplaced / 1e6).toFixed(2) + 'M workers displaced';
        document.getElementById('simSoftwareRev').innerText = '$' + (softwareRev / 1e9).toFixed(1) + 'B';
        document.getElementById('simNetDeficit').innerText = '-$' + (Math.abs(netDeficit) / 1e9).toFixed(1) + 'B';

        let aggregateDrawdown = 0;
        // Cohort 1
        const c1PE = 38.5 - derateSev * (38.5 - 16.0);
        const c1EPS = -Math.min(0.78, capexCut * 1.35 * 1.25);
        aggregateDrawdown += 0.14 * (((1 + c1EPS) * (c1PE / 38.5)) - 1);

        // Cohort 2
        const c2PE = 31.0 - derateSev * (31.0 - 19.0);
        const c2EPS = -Math.min(0.45, (capexCut / 0.10) * 0.036 + 0.09);
        aggregateDrawdown += 0.25 * (((1 + c2EPS) * (c2PE / 31.0)) - 1);

        // Cohort 3
        const c3PE = 27.0 - derateSev * (27.0 - 15.5);
        const c3EPS = -Math.min(0.35, (capexCut / 0.10) * 0.035);
        aggregateDrawdown += 0.045 * (((1 + c3EPS) * (c3PE / 27.0)) - 1);

        // Cohort 4
        const c4PE = 18.5 - derateSev * (18.5 - 15.0);
        const c4EPS = -Math.min(0.25, 0.08 + (capexCut * 0.08));
        aggregateDrawdown += 0.565 * (((1 + c4EPS) * (c4PE / 18.5)) - 1);

        const newIndex = baselineData.baseIndexLevel * (1 + aggregateDrawdown);
        document.getElementById('simIndexLevel').innerText = newIndex.toLocaleString(undefined, {{maximumFractionDigits: 0}});
        document.getElementById('simDrawdownPct').innerText = (aggregateDrawdown * 100).toFixed(1) + '% Drawdown';
    }}

    document.getElementById('dispJuniorSlider').addEventListener('input', updateSimulation);
    document.getElementById('dispMidSlider').addEventListener('input', updateSimulation);
    document.getElementById('captureSlider').addEventListener('input', updateSimulation);
    document.getElementById('capexCutSlider').addEventListener('input', updateSimulation);
    document.getElementById('derateSlider').addEventListener('input', updateSimulation);

    // Initialize Charts with maintainAspectRatio: false for constrained screens
    let histChart = null;
    function setHistZoom(xMin, xMax, yMin, yMax) {{
        if (!histChart) return;
        if (typeof histChart.resetZoom === 'function') histChart.resetZoom();
        histChart.options.scales.x.min = xMin;
        histChart.options.scales.x.max = xMax;
        histChart.options.scales.y.min = yMin;
        histChart.options.scales.y.max = yMax;
        histChart.update();
    }}
    function resetHistZoom() {{
        if (!histChart) return;
        histChart.options.scales.x.min = undefined;
        histChart.options.scales.x.max = undefined;
        histChart.options.scales.y.min = -65;
        histChart.options.scales.y.max = 0;
        if (typeof histChart.resetZoom === 'function') histChart.resetZoom();
        histChart.update();
    }}
    window.addEventListener('DOMContentLoaded', () => {{
        // Hero Chart: Historical Comparison & Scenario Corridor
        const histCanvas = document.getElementById('historicalComparisonChart');
        histCanvas.addEventListener('dblclick', resetHistZoom);
        histChart = new Chart(histCanvas, {{
            type: 'line',
            data: {{
                labels: [
                    'Peak (Month 0)', 
                    'Month 3', 
                    'Month 6', 
                    'Month 9', 
                    'Month 12', 
                    'Month 15', 
                    'Month 18', 
                    'Trough (~Month 20)'
                ],
                datasets: [
                    {{
                        label: 'AI Burst Range: Mild Scenario (-23.1%)',
                        data: [0, -6.0, -12.0, -17.0, -20.0, -22.0, -23.1, -23.1],
                        borderColor: 'rgba(56, 189, 248, 0.85)',
                        borderDash: [4, 4],
                        borderWidth: 2,
                        pointRadius: 2,
                        pointBackgroundColor: '#38bdf8',
                        fill: false
                    }},
                    {{
                        label: 'AI Burst Range: Systemic Scenario (-52.2%)',
                        data: [0, -15.0, -27.0, -38.0, -45.0, -49.0, -51.5, -52.2],
                        borderColor: 'rgba(239, 68, 68, 0.65)',
                        borderDash: [4, 4],
                        borderWidth: 2,
                        pointRadius: 2,
                        pointBackgroundColor: '#ef4444',
                        fill: '-1',
                        backgroundColor: 'rgba(239, 68, 68, 0.12)'
                    }},
                    {{
                        label: '2026 AI Bubble Burst: Base Case (-40.1%)',
                        data: [0, -12.0, -22.0, -31.0, -37.0, -39.0, -40.1, -40.1],
                        borderColor: '#ef4444',
                        backgroundColor: 'transparent',
                        borderWidth: 3.5,
                        pointRadius: 4,
                        pointBackgroundColor: '#ef4444',
                        fill: false
                    }},
                    {{
                        label: '2000–2002 Dot-Com Crash (-49.1%)',
                        data: [0, -8.0, -15.0, -24.0, -30.0, -38.0, -44.0, -49.1],
                        borderColor: '#f97316',
                        borderDash: [5, 5],
                        borderWidth: 2,
                        pointRadius: 3,
                        pointBackgroundColor: '#f97316',
                        fill: false
                    }},
                    {{
                        label: '2008 Great Financial Crisis (-56.8%)',
                        data: [0, -6.0, -12.0, -18.0, -42.0, -50.0, -54.0, -56.8],
                        borderColor: '#a855f7',
                        borderDash: [3, 3],
                        borderWidth: 2,
                        pointRadius: 3,
                        pointBackgroundColor: '#a855f7',
                        fill: false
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
                        labels: {{ 
                            color: '#94a3b8', 
                            font: {{ size: 10 }},
                            boxWidth: 22,
                            padding: 8
                        }} 
                    }},
                    tooltip: {{
                        callbacks: {{
                            label: function(context) {{
                                return context.dataset.label + ': ' + context.parsed.y.toFixed(1) + '%';
                            }}
                        }}
                    }},
                    zoom: {{
                        limits: {{
                            y: {{ min: -65, max: 5, minRange: 5 }}
                        }},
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
                    }}
                }},
                scales: {{
                    y: {{ 
                        max: 0, 
                        min: -65, 
                        title: {{ display: true, text: 'S&P 500 Drawdown (%)', color: '#94a3b8', font: {{ size: 11 }} }},
                        grid: {{ color: '#2e3a52' }}, 
                        ticks: {{ 
                            color: '#94a3b8',
                            includeBounds: false,
                            callback: function(value) {{
                                const rounded = Number(value.toFixed(1));
                                return (Object.is(rounded, -0) ? 0 : rounded) + '%';
                            }}
                        }} 
                    }},
                    x: {{ 
                        title: {{ display: true, text: 'Timeline (Months Elapsed from Market Peak)', color: '#94a3b8', font: {{ size: 11 }} }},
                        ticks: {{ color: '#94a3b8' }} 
                    }}
                }}
            }}
        }});

        // Chart 2: S&P 500 Cohort Drawdowns
        new Chart(document.getElementById('cohortDrawdownChart'), {{
            type: 'bar',
            data: {{
                labels: ['Cohort 1: Silicon', 'Cohort 2: Hyperscalers', 'Cohort 3: Power/REITs', 'Cohort 4: Broader 480', 'S&P 500 Total'],
                datasets: [{{
                    label: 'Price Drawdown (%)',
                    data: [-86.5, -46.9, -42.7, -25.3, -40.1],
                    backgroundColor: ['#ef4444', '#f97316', '#eab308', '#38bdf8', '#c084fc'],
                    borderRadius: 4
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    y: {{ max: 0, min: -100, grid: {{ color: '#2e3a52' }}, ticks: {{ color: '#94a3b8' }} }},
                    x: {{ ticks: {{ color: '#94a3b8' }} }}
                }}
            }}
        }});

        // Chart 3: CapEx Deficit
        new Chart(document.getElementById('capexDeficitChart'), {{
            type: 'bar',
            data: {{
                labels: ['Big-4 CapEx', 'Hardware D&A + Power', 'User Case Rev', 'Aggressive Rev'],
                datasets: [{{
                    label: '$ Billions (Annual)',
                    data: [710.0, 202.9, 39.9, 72.6],
                    backgroundColor: ['#38bdf8', '#ef4444', '#a855f7', '#10b981'],
                    borderRadius: 4
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    y: {{ grid: {{ color: '#2e3a52' }}, ticks: {{ color: '#94a3b8' }} }},
                    x: {{ ticks: {{ color: '#94a3b8' }} }}
                }}
            }}
        }});

        // Chart 4: Occupation Savings
        new Chart(document.getElementById('occupationSavingsChart'), {{
            type: 'bar',
            data: {{
                labels: ['Software Eng', 'Admin Clerks', 'Finance/Acct', 'Customer Ops', 'Legal', 'Marketing', 'Consulting'],
                datasets: [{{
                    label: 'Gross Annual Wage Savings ($B)',
                    data: [57.8, 38.6, 36.2, 31.4, 21.6, 19.8, 16.1],
                    backgroundColor: '#38bdf8',
                    borderRadius: 4
                }}]
            }},
            options: {{
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    x: {{ grid: {{ color: '#2e3a52' }}, ticks: {{ color: '#94a3b8' }} }},
                    y: {{ ticks: {{ color: '#94a3b8' }} }}
                }}
            }}
        }});

        // Chart 5: Debt Stack
        new Chart(document.getElementById('debtStackChart'), {{
            type: 'doughnut',
            data: {{
                labels: ['Bank Sub Lines ($220B)', 'Utility Grid Debt ($180B)', 'Data Center CMBS ($145B)', 'GPU Neocloud DDTLs ($68B)', 'Bank Warehouses ($55B)'],
                datasets: [{{
                    data: [220, 180, 145, 68, 55],
                    backgroundColor: ['#a855f7', '#38bdf8', '#f97316', '#ef4444', '#eab308'],
                    borderWidth: 1,
                    borderColor: '#121826'
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ position: 'bottom', labels: {{ color: '#94a3b8', font: {{ size: 10 }} }} }} }}
            }}
        }});

        // Chart 6: Bank Capital Stress
        new Chart(document.getElementById('bankStressChart'), {{
            type: 'bar',
            data: {{
                labels: ['Baseline (12.18%)', 'Mild (11.94%)', 'Base Burst (11.62%)', 'Systemic (11.23%)'],
                datasets: [{{
                    label: 'CET1 Ratio (%)',
                    data: [12.18, 11.94, 11.62, 11.23],
                    backgroundColor: ['#10b981', '#38bdf8', '#f97316', '#ef4444'],
                    borderRadius: 4
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    y: {{ min: 10.0, max: 13.0, grid: {{ color: '#2e3a52' }}, ticks: {{ color: '#94a3b8' }} }},
                    x: {{ ticks: {{ color: '#94a3b8' }} }}
                }}
            }}
        }});

        // Chart 7: Anthropic Liquidity & Take-or-Pay Outflow Trajectory (2026-2030)
        new Chart(document.getElementById('anthropicCashChart'), {{
            type: 'line',
            data: {{
                labels: ['2026E', '2027E', '2028E', '2029E', '2030E'],
                datasets: [
                    {{
                        label: 'Bull Case Cash Reserve ($B)',
                        data: {[r["ending_liquidity_billions"] for r in s1_scenarios["scenarios"]["agentic_singularity_bull"]["annual_projections"]]},
                        borderColor: '#10b981',
                        borderWidth: 2.5,
                        pointRadius: 3,
                        fill: false
                    }},
                    {{
                        label: 'Base Case Cash Reserve ($B)',
                        data: {[r["ending_liquidity_billions"] for r in s1_scenarios["scenarios"]["rational_enterprise_base"]["annual_projections"]]},
                        borderColor: '#38bdf8',
                        borderWidth: 3,
                        pointRadius: 4,
                        fill: false
                    }},
                    {{
                        label: 'Bear Case Cash Reserve ($B)',
                        data: {[r["ending_liquidity_billions"] for r in s1_scenarios["scenarios"]["ai_bubble_burst_bear"]["annual_projections"]]},
                        borderColor: '#ef4444',
                        borderWidth: 2.5,
                        pointRadius: 3,
                        fill: false
                    }},
                    {{
                        label: 'Scheduled Take-or-Pay Compute Floor ($B/yr)',
                        data: [22.0, 52.0, 86.0, 108.0, 115.0],
                        borderColor: '#f97316',
                        borderDash: [5, 5],
                        borderWidth: 2,
                        pointRadius: 3,
                        fill: false
                    }}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{ position: 'bottom', labels: {{ color: '#94a3b8', font: {{ size: 10 }}, boxWidth: 18 }} }}
                }},
                scales: {{
                    y: {{ grid: {{ color: '#2e3a52' }}, ticks: {{ color: '#94a3b8', callback: function(v) {{ return '$' + v + 'B'; }} }} }},
                    x: {{ ticks: {{ color: '#94a3b8' }} }}
                }}
            }}
        }});

        // Chart 8: Anthropic $688.6B Commitments by Counterparty
        new Chart(document.getElementById('anthropicCommitmentsChart'), {{
            type: 'bar',
            data: {{
                labels: ['Google Cloud + TPU', 'Broadcom / Apollo', 'SpaceX (xAI Infra)', 'Amazon AWS', 'Microsoft Azure'],
                datasets: [{{
                    label: 'Total Committed ($ Billions)',
                    data: [252.0, 161.2, 120.5, 110.0, 44.9],
                    backgroundColor: ['#38bdf8', '#a855f7', '#f97316', '#eab308', '#10b981'],
                    borderRadius: 4
                }}]
            }},
            options: {{
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    x: {{ grid: {{ color: '#2e3a52' }}, ticks: {{ color: '#94a3b8', callback: function(v) {{ return '$' + v + 'B'; }} }} }},
                    y: {{ ticks: {{ color: '#94a3b8' }} }}
                }}
            }}
        }});
    }});
</script>

</body>
</html>
"""
    return html_content


def generate_full_html_report():
    """Compile core HTML report for root index, docs, and src paths with valid relative nav links."""
    dash_path = SRC_DIR / "dashboard.html"
    docs_path = SRC_DIR.parent.parent / "docs" / "ai_bubble_burst_report.html"
    docs_index_path = SRC_DIR.parent.parent / "docs" / "index.html"
    root_index_path = SRC_DIR.parent.parent / "index.html"

    targets = [
        (dash_path, "dashboard.html", ""),
        (docs_path, "ai_bubble_burst_report.html", ""),
        (docs_index_path, "index.html", ""),
        (root_index_path, "index.html", "docs/"),
    ]
    for path, core_href, docs_prefix in targets:
        with open(path, "w", encoding="utf-8") as f:
            f.write(_build_report_html(core_href=core_href, docs_prefix=docs_prefix))

    print(
        f"Refreshed HTML report successfully at:\n- {dash_path}\n- {docs_path}\n- {docs_index_path}\n- {root_index_path}"
    )


if __name__ == "__main__":
    generate_full_html_report()
