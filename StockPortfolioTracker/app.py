"""Portfolio Tracker - Web version (Flask)
Run:  python app.py   then open http://127.0.0.1:5000
Uses constituents.csv to validate tickers, yfinance for live prices,
and rewrites portfolio_summary.csv after every change.
"""

import csv
import os
from datetime import datetime

import pandas as pd
from flask import (Flask, redirect, render_template_string, request,
                   send_file, url_for)

app = Flask(__name__)

DATASET = "constituents.csv"
DATASET_URL = ("https://raw.githubusercontent.com/datasets/"
               "s-and-p-500-companies/master/data/constituents.csv")
OUTPUT_CSV = "portfolio_summary.csv"

portfolio = {}   # {ticker: {"buy_price": x, "qty": y}}


# ---------- Data ----------

def load_companies():
    try:
        if os.path.exists(DATASET) and os.path.getsize(DATASET) > 0:
            df = pd.read_csv(DATASET)
        else:
            df = pd.read_csv(DATASET_URL)
            df.to_csv(DATASET, index=False)
        df.columns = df.columns.str.strip()
        lower = {c.lower(): c for c in df.columns}
        sym = lower.get("symbol") or lower.get("ticker")
        name = lower.get("security") or lower.get("name")
        symbols = df[sym].astype(str).str.upper().str.strip()
        sec = lower.get("gics sector")
        if sec:
            SECTORS.update(dict(zip(symbols, df[sec].fillna("Other"))))
        return dict(zip(symbols, df[name].fillna("")))
    except Exception as e:
        print(f"Could not load dataset ({e}). Tickers will not be validated.")
        return {}


SECTORS = {}
COMPANIES = load_companies()


def get_price(ticker):
    try:
        import yfinance as yf
        hist = yf.Ticker(ticker.replace(".", "-")).history(period="1d")
        if not hist.empty:
            return float(hist["Close"].iloc[-1])
    except Exception:
        pass
    return None


def build_rows():
    rows = []
    for t, p in portfolio.items():
        price = get_price(t)
        invested = p["buy_price"] * p["qty"]
        value = price * p["qty"] if price is not None else None
        gain = value - invested if value is not None else None
        rows.append({
            "ticker": t, "company": COMPANIES.get(t, ""), "sector": SECTORS.get(t, "Other"),
            "qty": p["qty"], "buy_price": p["buy_price"],
            "current_price": price, "invested": invested,
            "market_value": value, "gain_loss": gain,
            "gain_loss_pct": gain / invested * 100 if gain is not None else None,
        })
    return rows


def totals(rows):
    ok = [r for r in rows if r["market_value"] is not None]
    inv = sum(r["invested"] for r in ok)
    val = sum(r["market_value"] for r in ok)
    pct = (val - inv) / inv * 100 if inv else 0
    return {"invested": inv, "value": val, "gain": val - inv, "pct": pct}


def save_csv(rows, tot):
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fields = ["timestamp", "ticker", "company", "sector", "qty", "buy_price",
              "current_price", "invested", "market_value",
              "gain_loss", "gain_loss_pct"]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            out = {k: (round(v, 2) if isinstance(v, float) else v)
                   for k, v in r.items()}
            out["timestamp"] = stamp
            w.writerow(out)
        w.writerow({"timestamp": stamp, "ticker": "TOTAL",
                    "invested": round(tot["invested"], 2),
                    "market_value": round(tot["value"], 2),
                    "gain_loss": round(tot["gain"], 2),
                    "gain_loss_pct": round(tot["pct"], 2)})


# ---------- Page ----------

PAGE = """
<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Portfolio Tracker</title>
<style>
 :root{--bg:#f3f5f9;--card:#ffffff;--text:#0b1f3a;--muted:#5d6b82;--line:#dfe5ee;--input:#c7d1e0;
  --accent:#0b3d91;--gold:#b8941f;--up:#0a8f55;--down:#c93a3a;--kpi:#f7f9fc}
 :root[data-theme="dark"]{--bg:#07111f;--card:#0e1d33;--text:#e6edf7;--muted:#8fa0b8;--line:#1e3050;--input:#2a4068;
  --accent:#d4af37;--gold:#d4af37;--up:#2ecc8f;--down:#ff5c5c;--kpi:#0a1729}
 body{font-family:"Segoe UI",system-ui,Arial,sans-serif;background:var(--bg);color:var(--text);margin:0;transition:background .2s,color .2s}
 *{box-sizing:border-box}
 main{width:100%;max-width:none;margin:0;padding:18px clamp(14px,3vw,40px)}
 .top{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:20px 22px;border-radius:14px;margin-bottom:14px;
  background:linear-gradient(135deg,#0b1f3a 0%,#12396b 100%);border-bottom:3px solid #d4af37}
 .top h1{margin:0;font-size:1.5rem;color:#fff;letter-spacing:.3px}
 .top h1 span{color:#d4af37}
 .top small{display:block;color:#a9bbd6;font-size:.8rem;margin-top:2px;letter-spacing:.8px;text-transform:uppercase}
 .card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:14px}
 .card h3{margin:0 0 12px;font-size:.8rem;letter-spacing:1px;text-transform:uppercase;color:var(--muted)}
 form{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
 input{padding:10px;border:1px solid var(--input);border-radius:8px;font-size:1rem;width:100%;box-sizing:border-box;background:var(--kpi);color:var(--text)}
 input:focus{outline:2px solid var(--gold);border-color:transparent}
 button{padding:10px 16px;border:0;border-radius:8px;background:#0b3d91;color:#fff;font-size:1rem;font-weight:600;cursor:pointer}
 :root[data-theme="dark"] button:not(.theme):not(.red){background:#d4af37;color:#07111f}
 button.red{background:var(--down);color:#fff}
 button.theme{background:rgba(255,255,255,.1);color:#fff;border:1px solid rgba(255,255,255,.35);font-weight:500;font-size:.9rem}
 .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:14px}
 .kpi{background:var(--kpi);border:1px solid var(--line);border-left:4px solid var(--gold);border-radius:10px;padding:12px 14px}
 .kpi small{display:block;color:var(--muted);font-size:.72rem;letter-spacing:.8px;text-transform:uppercase}
 .kpi b{font-size:1.35rem;font-variant-numeric:tabular-nums}
 .kpi.up{border-left-color:var(--up)}.kpi.down{border-left-color:var(--down)}
 table{width:100%;border-collapse:collapse;font-size:.92rem;font-variant-numeric:tabular-nums}
 th,td{padding:9px 6px;text-align:right;border-bottom:1px solid var(--line)}
 th{font-size:.7rem;letter-spacing:.8px;text-transform:uppercase;color:var(--muted);border-bottom:2px solid var(--gold)}
 th:first-child,td:first-child{text-align:left}
 td:first-child{font-weight:700}
 .up{color:var(--up)}.down{color:var(--down)}
 .err{color:var(--down);margin:0 0 10px}
 .wrap{overflow-x:auto}
 .charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
 .muted{color:var(--muted)}
 .layout{display:grid;grid-template-columns:minmax(0,1fr);gap:0 16px;align-items:start}
 @media (min-width:1000px){
  .layout:not(.single){grid-template-columns:minmax(0,1.25fr) minmax(0,1fr)}
  .layout:not(.single) .charts{grid-template-columns:1fr}
  .layout.single .charts{grid-template-columns:repeat(3,minmax(0,1fr))}
 }
 button.theme+button.theme{margin-left:8px}
 .btns{display:flex;gap:8px}

 .top{position:sticky;top:8px;z-index:20;backdrop-filter:blur(6px);box-shadow:0 6px 18px rgba(0,0,0,.18)}
 .brand{display:flex;align-items:center;gap:12px}
 a.dl{color:#fff;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.35);text-decoration:none;padding:10px 16px;border-radius:8px;font-size:.9rem;display:inline-block}
 .hero{margin:4px 2px 14px}.hero h2{margin:0;font-size:1.25rem}.hero p{margin:2px 0 0;font-size:.85rem}
 .foot{text-align:center;color:var(--muted);font-size:.78rem;padding:18px 0 8px;border-top:1px solid var(--line);margin-top:6px}
 tbody tr:hover td{background:var(--kpi)}
</style>
<script>
(function(){var t=null;try{t=localStorage.getItem("theme")}catch(e){}
if(!t)t=window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";
document.documentElement.setAttribute("data-theme",t)})();
</script>
<script>
(function(){var t=null;try{t=localStorage.getItem("theme")}catch(e){}
if(!t)t=window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";
document.documentElement.setAttribute("data-theme",t)})();
</script></head><body><main>
<div class="top">
 <div class="brand"><svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true"><rect width="34" height="34" rx="8" fill="#d4af37"/><path d="M7 23l7-7 5 5 8-10" fill="none" stroke="#0b1f3a" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>
  <div><h1>Portfolio <span>Tracker</span></h1><small>Equities &middot; S&amp;P 500</small></div></div>
 <div class="btns"><a class="theme dl" href="{{ url_for('download') }}">Export CSV</a>
  <button class="theme" id="fsBtn" type="button">Full screen</button>
  <button class="theme" id="themeBtn" type="button">Dark mode</button></div>
</div>
<div class="hero"><div><h2>Market overview</h2><p class="muted">Updated {{ updated }} &middot; prices via Yahoo Finance</p></div></div>
<div class="layout{% if not chart.labels %} single{% endif %}">
<div>
<div class="card">
 <h3>Add holding</h3>
 {% if error %}<p class="err">{{ error }}</p>{% endif %}
 <form method="post" action="{{ url_for('add') }}">
  <input name="ticker" list="tickers" placeholder="Ticker (e.g. AAPL)" autocomplete="off" required>
  <datalist id="tickers">{% for t, n in companies.items() %}<option value="{{ t }}">{{ n }}</option>{% endfor %}</datalist>
  <input name="buy_price" type="number" step="any" min="0" placeholder="Buy price" required>
  <input name="qty" type="number" step="any" min="0" placeholder="Quantity" required>
  <button>Add holding</button>
 </form>
</div>
<div class="card">
 <h3>Holdings</h3>
 <div class="kpis">
  <div class="kpi"><small>Total invested</small><b>${{ "{:,.2f}".format(tot.invested) }}</b></div>
  <div class="kpi"><small>Current value</small><b>${{ "{:,.2f}".format(tot.value) }}</b></div>
  <div class="kpi {{ 'up' if tot.gain >= 0 else 'down' }}"><small>Total gain / loss</small>
   <b class="{{ 'up' if tot.gain >= 0 else 'down' }}">{{ "{:+,.2f}".format(tot.gain) }} ({{ "{:+.2f}".format(tot.pct) }}%)</b></div>
  {% if best %}
  <div class="kpi up"><small>Best performer</small><b>{{ best.ticker }} <span class="up">{{ "{:+.2f}".format(best.gain_loss_pct) }}%</span></b></div>
  <div class="kpi {{ 'up' if worst.gain_loss_pct >= 0 else 'down' }}"><small>Weakest performer</small><b>{{ worst.ticker }} <span class="{{ 'up' if worst.gain_loss_pct >= 0 else 'down' }}">{{ "{:+.2f}".format(worst.gain_loss_pct) }}%</span></b></div>
  {% endif %}
 </div>
 <div class="wrap"><table>
  <tr><th>Ticker</th><th>Company</th><th>Qty</th><th>Buy</th><th>Now</th>
      <th>Value</th><th>Gain/Loss</th><th></th></tr>
  {% for r in rows %}
  <tr>
   <td>{{ r.ticker }}</td><td>{{ r.company }}</td>
   <td>{{ "%.2f"|format(r.qty) }}</td><td>{{ "%.2f"|format(r.buy_price) }}</td>
   {% if r.current_price is not none %}
    <td>{{ "%.2f"|format(r.current_price) }}</td>
    <td>{{ "{:,.2f}".format(r.market_value) }}</td>
    <td class="{{ 'up' if r.gain_loss >= 0 else 'down' }}">{{ "{:+.2f}".format(r.gain_loss_pct) }}%</td>
   {% else %}<td colspan="3">price unavailable</td>{% endif %}
   <td><form method="post" action="{{ url_for('remove', ticker=r.ticker) }}" style="display:block">
        <button class="red" style="padding:4px 10px">x</button></form></td>
  </tr>
  {% else %}<tr><td colspan="8" class="muted" style="text-align:center">No holdings yet.</td></tr>
  {% endfor %}
 </table></div>
 <p class="muted" style="font-size:.85rem">Summary saved to {{ csv_name }} on every change.</p>
 <form method="post" action="{{ url_for('clear') }}" style="display:block"><button class="red">Clear portfolio</button></form>
</div>
</div>
<div>
<div class="card" {% if not chart.labels %}style="display:none"{% endif %}>
 <h3>Charts</h3>
 <div class="charts">
  <div><canvas id="gainChart"></canvas></div>
  <div><canvas id="valueChart"></canvas></div>
  <div><canvas id="allocChart"></canvas></div>
  <div><canvas id="sectorChart"></canvas></div>
 </div>
</div>
</div>
</div>
<footer class="foot">Prices are provided by Yahoo Finance via yfinance and may be delayed.
 For educational purposes only. This is not investment advice.</footer>
</main>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script>
const C = {{ chart|tojson }};
let charts = [];
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

function buildCharts() {
  charts.forEach(c => c.destroy());
  charts = [];
  if (!C.labels.length) return;
  Chart.defaults.color = css("--text");
  Chart.defaults.borderColor = css("--line");
  const up = css("--up"), down = css("--down"), accent = css("--accent");
  charts.push(new Chart(document.getElementById("gainChart"), {
    type: "bar",
    data: {labels: C.labels, datasets: [{label: "Gain/Loss %", data: C.gain_pct,
      backgroundColor: C.gain_pct.map(v => v >= 0 ? up : down)}]},
    options: {plugins: {title: {display: true, text: "Gain/Loss % per holding"}, legend: {display: false}}}
  }));
  charts.push(new Chart(document.getElementById("valueChart"), {
    type: "bar",
    data: {labels: C.labels, datasets: [
      {label: "Invested", data: C.invested, backgroundColor: "#6b7f9e"},
      {label: "Current value", data: C.value, backgroundColor: accent}]},
    options: {plugins: {title: {display: true, text: "Invested vs current value ($)"}}}
  }));
  charts.push(new Chart(document.getElementById("allocChart"), {
    type: "doughnut",
    data: {labels: C.labels, datasets: [{data: C.value, borderColor: css("--card"),
      backgroundColor: ["#d4af37","#12396b","#2ecc8f","#6b7f9e","#b8941f","#3a6ea5","#8fa0b8","#0b1f3a"]}]},
    options: {plugins: {title: {display: true, text: "Portfolio allocation"}}}
  }));
  charts.push(new Chart(document.getElementById("sectorChart"), {
    type: "bar",
    data: {labels: C.sector_labels, datasets: [{label: "Value ($)", data: C.sector_values, backgroundColor: accent}]},
    options: {indexAxis: "y", plugins: {title: {display: true, text: "Value by sector ($)"}, legend: {display: false}}}
  }));
}

function setTheme(t) {
  document.documentElement.setAttribute("data-theme", t);
  try { localStorage.setItem("theme", t); } catch (e) {}
  document.getElementById("themeBtn").textContent = t === "dark" ? "Light mode" : "Dark mode";
  buildCharts();
}

document.getElementById("themeBtn").addEventListener("click", () => {
  setTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
});
setTheme(document.documentElement.getAttribute("data-theme"));

const fsBtn = document.getElementById("fsBtn");
fsBtn.addEventListener("click", () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen().catch(() => {});
});
document.addEventListener("fullscreenchange", () => {
  fsBtn.textContent = document.fullscreenElement ? "Exit full screen" : "Full screen";
});
</script>
</body></html>
"""


def render(error=None):
    rows = build_rows()
    tot = totals(rows)
    save_csv(rows, tot)
    ok = [r for r in rows if r["market_value"] is not None]
    chart = {
        "labels": [r["ticker"] for r in ok],
        "gain_pct": [round(r["gain_loss_pct"], 2) for r in ok],
        "invested": [round(r["invested"], 2) for r in ok],
        "value": [round(r["market_value"], 2) for r in ok],
    }
    sectors = {}
    for r in ok:
        sectors[r["sector"]] = sectors.get(r["sector"], 0) + r["market_value"]
    chart["sector_labels"] = list(sectors)
    chart["sector_values"] = [round(v, 2) for v in sectors.values()]
    best = max(ok, key=lambda r: r["gain_loss_pct"]) if ok else None
    worst = min(ok, key=lambda r: r["gain_loss_pct"]) if ok else None
    return render_template_string(PAGE, rows=rows, tot=tot, error=error,
                                  csv_name=OUTPUT_CSV, chart=chart,
                                  best=best, worst=worst, companies=COMPANIES,
                                  updated=datetime.now().strftime("%d %b %Y, %H:%M"))


@app.get("/")
def index():
    return render()


@app.post("/add")
def add():
    ticker = request.form.get("ticker", "").strip().upper()
    try:
        buy = float(request.form["buy_price"])
        qty = float(request.form["qty"])
    except (KeyError, ValueError):
        return render("Enter valid numbers.")
    if buy <= 0 or qty <= 0:
        return render("Buy price and quantity must be greater than 0.")
    if COMPANIES and ticker not in COMPANIES:
        return render(f"{ticker or 'That ticker'} is not in the S&P 500 dataset.")
    if ticker in portfolio:
        old = portfolio[ticker]
        total = old["qty"] + qty
        buy = (old["buy_price"] * old["qty"] + buy * qty) / total
        qty = total
    portfolio[ticker] = {"buy_price": buy, "qty": qty}
    return redirect(url_for("index"))


@app.post("/remove/<ticker>")
def remove(ticker):
    portfolio.pop(ticker, None)
    return redirect(url_for("index"))


@app.get("/download")
def download():
    return send_file(os.path.abspath(OUTPUT_CSV), as_attachment=True)


@app.post("/clear")
def clear():
    portfolio.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
