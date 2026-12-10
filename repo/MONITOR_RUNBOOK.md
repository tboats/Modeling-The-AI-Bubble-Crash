# AI Bubble Crash Monitor — Update Runbook

Standard operating procedure to prevent blind spots across Signposts 1–4 during periodic monitor updates.

---

## Step 1: Run Automated Preflight Telemetry

Run the preflight script before performing any news searches or scoring:

```bash
.venv/bin/python Projects/ai-bubble-burst-model/repo/src/preflight_check.py
```

This automatically pulls:
1. **6-Month Cycle Peaks, Post-Peak Lows, and Current Closes** via Yahoo Finance across `^GSPC`, `^IXIC`, Neoclouds (`CRWV`, `NBIS`, `APLD`), Silicon & Cooling (`NVDA`, `AMD`, `MU`, `TSM`, `AVGO`, `VRT`, `ANET`), and Hyperscalers (`ORCL`, `GOOGL`, `META`, `MSFT`, `AMZN`).
2. **`≥ 3.0%` Relative Divergence Alerts**: Automatically flags any monitored constituent diverging from `^GSPC` by `≥ 3.0%` on the day—capturing company-specific catalysts (such as site halts or financing shocks) before scoring.
3. **Official BLS Nonfarm Payrolls (`CES0000000001`)**: Pulls the latest monthly print and 3-month rolling average.
4. **Mandatory Search Sweep Queries**: Outputs the exact Signpost 1–4 queries plus dynamic ticker lookups.

---

## Step 2: Execute All Mandatory Search Sweeps

Never limit searches solely to mega-cap public tickers (`NVDA`, `ORCL`, `Big-4`). Run all sweeps printed by `preflight_check.py`:

| Sweep | Target Entities | Signal Focus (Catch Early) |
| :--- | :--- | :--- |
| **1. Tier-2 Builders & Physical Sites** | Nscale, CoreWeave, Crusoe, Lambda, Nebius, Applied Digital, QTS, Vantage | `paused`, `halted`, `ramp-down`, `canceled`, `moratorium`, stalled project debt, or utility interconnection withdrawals |
| **2. AI Lab Cash Burn & Hyperscalers** | OpenAI, Anthropic, xAI, MSFT, GOOGL, AMZN, META, ORCL | ARR plateaus/misses, CapEx pauses, negative FCF guidance, `\$450B` debt wave friction |
| **3. Upstream Silicon & Cooling** | TSMC (`CoWoS`), SK Hynix (`HBM4`), Micron (`MU`), Broadcom, Vertiv, Eaton | Order deferrals, wafer push-outs, inventory digestion, SEC `NT 10-Q` / `8-K` control or probe disclosures |
| **4. Credit & CDS Markets** | `CRWV`, `ORCL`, `NVDA`, SoftBank, Bank Warehouses | 5-year CDS bps milestones, distressed bond yields, vendor backstop/guarantee pullbacks |
| **5. Macro & Rates** | FOMC, BLS (`CES0000000001`), Core PCE | Rate hikes/cuts, stagflationary divergence (negative payrolls + sticky inflation) |
| **6. Outlier Ticker Check** | Every `≥ 3.0%` divergence flagged by `preflight_check.py` | Specific news explaining outsized single-day divergence vs. `^GSPC` |

---

## Step 3: Signpost Scoring Rubric & Weighting

Compute the **Composite Burst Risk Index (`0–100`)** via deterministic weighted sum in [`generate_monitor_infographic.py`](src/generate_monitor_infographic.py):

$$\text{Risk Index} = 0.35 S_{\text{CapEx}} + 0.30 S_{\text{Supply}} + 0.25 S_{\text{Credit}} + 0.10 S_{\text{Macro}}$$

* **Threshold Bands (Stoplights & Composite Gauge)**:
  * `0–24` **Benign** (🟢 Green)
  * `25–49` **Elevated Watch** (🟡 Amber starts at `40` on individual signposts; `25–49` overall)
  * `50–74` **Active Warning** (🟠 Orange overall; `70+` turns an individual signpost 🔴 Red)
  * `75–100` **Systemic Waterfall** (🔴 Red overall)
* **Explicit Flip Triggers**:
  * **Signpost 1 Turns Amber (`40–69`)**: Major flagship hyperscaler-backed site pause (e.g., Nscale WV) or AI lab ARR miss validating monetization limits. **Turns Red (`70+`)**: Formal Big-4/Oracle CapEx cut or `>+10%` slowdown in 2027 guidance.
  * **Signpost 2 Turns Amber/Red (`40+` / `70+`)**: Documented TSMC CoWoS wafer deferrals, HBM4 cancellations, or export-control shipment halts.
  * **Signpost 3 (`Credit`)**: Elevated Red (`70+`) whenever high-yield neocloud CDS exceeds `1,000 bps` or IG hyperscaler CDS breaches `250+ bps`; `90+` if bank warehouse/CMBS syndications fail to clear.
  * **Signpost 4 (`Macro`)**: Turns Red (`70+`) if FOMC tightens into contracting payrolls or `^GSPC` breaks deeper into the modeled bear corridor (`<-13%`).

---

## Step 4: Update, Recompile, Test, and Deploy

1. Update [`repo/data/bubble_monitor_status.json`](data/bubble_monitor_status.json):
   * Update `metadata`, `market_benchmark`, `regime_assessment`, `signposts`, `cohort_telemetry`, `cds_history`, `payrolls_history`, `next_30d_watchlist`, and append new entries to `actual_points` & `history_log`.
2. Recompile all three linked suite pages so navigation pills and banners stay synchronized:
   ```bash
   .venv/bin/python Projects/ai-bubble-burst-model/repo/src/generate_report_html.py
   .venv/bin/python Projects/ai-bubble-burst-model/repo/src/generate_monitor_infographic.py
   .venv/bin/python Projects/ai-bubble-burst-model/repo/src/generate_anthropic_s1_html.py
   ```
3. Run the full verification suite:
   ```bash
   .venv/bin/pytest Projects/ai-bubble-burst-model/repo/tests
   ```
4. Inspect output visually (`open Projects/ai-bubble-burst-model/docs/ai_bubble_monitor.html`) and commit + push when approved.
