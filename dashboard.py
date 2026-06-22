"""
Generates a static HTML dashboard from the market microstructure
analysis: spread decomposition, order flow toxicity, and execution
quality side by side, all on one page you open directly in a browser,
no server required.

Run with: python3 dashboard.py
Then open dashboard.html in any browser.
"""

import html
import json

from microstructure import run_full_evaluation


def render_table(headers, rows):
    head = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    body = ""
    for row in rows:
        cells = "".join(f"<td>{html.escape('' if v is None else str(v))}</td>" for v in row)
        body += f"<tr>{cells}</tr>"
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def build_data():
    result = run_full_evaluation(seed=7)
    s = result["spread"]
    p = result["pin"]
    t = result["tca"]

    spread_rows = [
        ("Observed half-spread", f"{s['observed_half_spread']:.4f}", f"{s['true_half_spread']:.4f}", "Exact"),
        ("Roll model estimate", f"{s['roll_half_spread']:.4f}", f"{s['true_half_spread']:.4f}", "Approximate"),
        ("Adverse component", f"{s['adverse_component']:.4f}", f"{s['true_adverse_component']:.4f}", "Directional"),
        ("Inventory component", f"{s['inventory_component']:.4f}", f"{s['true_inventory_component']:.4f}", "Directional"),
        ("Adverse fraction", f"{s['adverse_fraction']:.3f}", f"{s['true_adverse_fraction']:.3f}", "Directional"),
    ]

    pin_rows = [
        ("VPIN estimate", f"{p['vpin']:.3f}", f"{p['true_pin']:.3f}"),
        ("Avg daily buys", f"{p['avg_daily_buys']:.1f}", "—"),
        ("Avg daily sells", f"{p['avg_daily_sells']:.1f}", "—"),
        ("Order imbalance (shares/day)", f"{p['order_imbalance']:+.1f}", "—"),
        ("Informed days", f"{p['informed_days_pct']:.1%}", "—"),
    ]

    tca_rows = [
        ("Orders analyzed", str(t["n_orders"]), "—"),
        ("Total notional", f"${t['total_notional']:,.0f}", "—"),
        ("Avg arrival slippage", f"{t['avg_arrival_slippage_bps']:.2f} bps", "Lower is better"),
        ("Avg VWAP slippage", f"{t['avg_vwap_slippage_bps']:.2f} bps", "Lower is better"),
        ("Avg implementation shortfall", f"{t['avg_impl_shortfall_bps']:.2f} bps", "Lower is better"),
        ("Orders beating arrival price", f"{t['pct_beating_arrival']:.1%}", "Higher is better"),
    ]

    size_rows = [
        (row["size_bucket"], f"{row['arrival_slippage_bps']:.2f} bps")
        for _, row in t["size_breakdown"].iterrows()
    ]

    # Mid price series for the chart (first 500 ticks for clarity)
    quotes = result["quotes"].head(500)
    ticks = quotes["tick"].tolist()
    mid = [round(float(v), 4) for v in quotes["mid"]]
    bid = [round(float(v), 4) for v in quotes["bid"]]
    ask = [round(float(v), 4) for v in quotes["ask"]]

    return {
        "spread_rows": spread_rows,
        "pin_rows": pin_rows,
        "tca_rows": tca_rows,
        "size_rows": size_rows,
        "ticks": ticks,
        "mid": mid,
        "bid": bid,
        "ask": ask,
    }


def build_html(data):
    ticks_json = json.dumps(data["ticks"])
    mid_json = json.dumps(data["mid"])
    bid_json = json.dumps(data["bid"])
    ask_json = json.dumps(data["ask"])

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Market Microstructure Dashboard</title>
<style>
  body {{ font-family: -apple-system, Helvetica, Arial, sans-serif; background: #f5f6f8; color: #1a1a1a; margin: 0; padding: 32px; }}
  h1 {{ color: #1B3A5C; margin-bottom: 4px; }}
  .subtitle {{ color: #5a5a5a; margin-bottom: 28px; }}
  .source-link {{ display: inline-block; margin-bottom: 20px; font-size: 13px; }}
  .source-link a {{ color: #1B3A5C; text-decoration: none; font-weight: 600; }}
  .source-link a:hover {{ text-decoration: underline; }}
  .card {{ background: #ffffff; border-radius: 8px; padding: 20px 24px; margin-bottom: 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
  .card h2 {{ color: #1B3A5C; font-size: 16px; margin-top: 0; border-bottom: 1px solid #e2e2e2; padding-bottom: 8px; }}
  .note {{ font-size: 13px; color: #5a5a5a; margin-bottom: 14px; }}
  .takeaway {{ font-size: 13px; line-height: 1.6; color: #2a2a2a; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }}
  th {{ text-align: left; background: #1B3A5C; color: #fff; padding: 8px 10px; }}
  td {{ padding: 8px 10px; border-bottom: 1px solid #ececec; }}
  tr:nth-child(even) td {{ background: #fafafa; }}
  canvas {{ width: 100%; height: 200px; }}
</style>
</head>
<body>
  <h1>Market Microstructure</h1>
  <div class="subtitle">Spread decomposition, order flow toxicity, and execution quality</div>
  <div class="source-link"><a href="https://github.com/yuschajp/microstructure">View source on GitHub &rarr;</a></div>

  <div class="card">
    <h2>Quote stream (first 500 ticks)</h2>
    <div class="note">Synthetic bid, mid, and ask. Half-spread is fixed at 0.05; the mid follows a random walk with informed order flow embedded.</div>
    <canvas id="quoteChart"></canvas>
  </div>

  <div class="card">
    <h2>Spread decomposition</h2>
    <div class="note">Roll model and post-trade drift estimators applied to 3,000 synthetic ticks with a known adverse selection fraction of 40%. Estimates are approximate, which is a feature of all microstructure estimation on finite samples, not a flaw specific to synthetic data.</div>
    {render_table(["Metric", "Estimated", "True", "Accuracy"], data["spread_rows"])}
  </div>

  <div class="card">
    <h2>Order flow toxicity (VPIN)</h2>
    <div class="note">VPIN estimated from 60 days of synthetic buy/sell order counts with a known true PIN of 0.28. VPIN overestimates slightly due to the same noise-vs-signal tradeoff that affects full PIN estimation.</div>
    {render_table(["Metric", "Value", "Notes"], data["pin_rows"])}
  </div>

  <div class="card">
    <h2>Execution quality (TCA)</h2>
    <div class="note">200 synthetic orders with market impact proportional to order size plus execution skill noise.</div>
    {render_table(["Metric", "Value", "Notes"], data["tca_rows"])}
    <div style="margin-top: 16px;"><strong style="font-size: 13px; color: #1B3A5C;">Arrival slippage by order size</strong></div>
    {render_table(["Size bucket", "Avg arrival slippage"], data["size_rows"])}
  </div>

  <div class="card">
    <h2>Product takeaway</h2>
    <div class="takeaway">The three modules tell a connected cost-of-liquidity story: the spread decomposition tells you what it costs to trade and why; the order flow toxicity measure tells you how much of the flow looks informed, which drives that adverse selection cost; and the TCA tells you whether a given trader or algorithm is managing that cost well or simply paying it.<br><br>The honest finding on estimation: microstructure parameters are hard to recover precisely, even from data where the ground truth is known. The Roll model is directionally correct but sensitive to mid-price autocorrelation; the adverse selection estimator undershoots on finite samples. This is the same limitation practitioners face on real tick data, and knowing it is part of using these models correctly.</div>
  </div>

<script>
const ticks = {ticks_json};
const mid = {mid_json};
const bid = {bid_json};
const ask = {ask_json};

const canvas = document.getElementById('quoteChart');
const ctx = canvas.getContext('2d');
canvas.width = canvas.offsetWidth;
canvas.height = 200;

const w = canvas.width, h = canvas.height;
const pad = {{ left: 60, right: 20, top: 20, bottom: 30 }};
const plotW = w - pad.left - pad.right;
const plotH = h - pad.top - pad.bottom;

const allVals = [...mid, ...bid, ...ask];
const minV = Math.min(...allVals);
const maxV = Math.max(...allVals);

function xPos(i) {{ return pad.left + (i / (ticks.length - 1)) * plotW; }}
function yPos(v) {{ return pad.top + plotH - ((v - minV) / (maxV - minV)) * plotH; }}

ctx.strokeStyle = '#e8e8e8'; ctx.lineWidth = 1;
for (let i = 0; i <= 3; i++) {{
  const y = pad.top + (plotH / 3) * i;
  ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke();
  const val = maxV - ((maxV - minV) / 3) * i;
  ctx.fillStyle = '#888'; ctx.font = '11px sans-serif'; ctx.textAlign = 'right';
  ctx.fillText(val.toFixed(2), pad.left - 4, y + 4);
}}

function drawLine(data, color, lw) {{
  ctx.beginPath(); ctx.strokeStyle = color; ctx.lineWidth = lw;
  data.forEach((v, i) => {{ i === 0 ? ctx.moveTo(xPos(i), yPos(v)) : ctx.lineTo(xPos(i), yPos(v)); }});
  ctx.stroke();
}}

drawLine(bid, '#e0e0e0', 1);
drawLine(ask, '#e0e0e0', 1);
drawLine(mid, '#1B3A5C', 1.5);

const legendItems = [
  {{ label: 'Mid', color: '#1B3A5C' }},
  {{ label: 'Bid / Ask', color: '#aaa' }},
];
let lx = pad.left;
legendItems.forEach(item => {{
  ctx.strokeStyle = item.color; ctx.lineWidth = 2; ctx.setLineDash([]);
  ctx.beginPath(); ctx.moveTo(lx, pad.top - 7); ctx.lineTo(lx + 18, pad.top - 7); ctx.stroke();
  ctx.fillStyle = '#333'; ctx.font = '12px sans-serif'; ctx.textAlign = 'left';
  ctx.fillText(item.label, lx + 22, pad.top - 3);
  lx += ctx.measureText(item.label).width + 45;
}});
</script>
</body>
</html>"""


def main():
    data = build_data()
    output = build_html(data)
    with open("dashboard.html", "w") as f:
        f.write(output)
    print("Wrote dashboard.html -- open it in your browser to view it.")


if __name__ == "__main__":
    main()
