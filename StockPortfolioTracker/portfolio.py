"""Investment Portfolio Tracker
- Uses constituents.csv (S&P 500 dataset: Symbol, Security, ...) to validate
  tickers and show company names.
- Gets current prices live via yfinance (manual entry if unavailable).
- Prints a report and appends results to portfolio_summary.csv.
"""

import csv
import os
from datetime import datetime

import pandas as pd

DATASET = "constituents.csv"
OUTPUT_CSV = "portfolio_summary.csv"
DATASET_URL = ("https://raw.githubusercontent.com/datasets/"
               "s-and-p-500-companies/master/data/constituents.csv")


def _read_dataset():
    """Try the local file first; if missing/empty/broken, download it."""
    if os.path.exists(DATASET) and os.path.getsize(DATASET) > 0:
        try:
            return pd.read_csv(DATASET)
        except Exception:
            print(f"{DATASET} is unreadable, downloading a fresh copy...")
    else:
        print(f"{DATASET} is missing or empty, downloading a fresh copy...")
    df = pd.read_csv(DATASET_URL)
    try:
        df.to_csv(DATASET, index=False)  # repair the local file
    except OSError:
        pass
    return df


def load_companies():
    """Return {ticker: company name}. Detects column names automatically."""
    try:
        df = _read_dataset()
        df.columns = df.columns.str.strip()
        lower = {c.lower(): c for c in df.columns}

        sym_col = next((lower[k] for k in ("symbol", "ticker") if k in lower), None)
        name_col = next((lower[k] for k in ("security", "name", "company", "shortname")
                         if k in lower), None)
        if sym_col is None:
            print(f"Dataset columns found: {list(df.columns)}")
            raise KeyError("no Symbol/Ticker column")

        names = df[name_col].fillna("") if name_col else [""] * len(df)
        return dict(zip(df[sym_col].astype(str).str.upper().str.strip(), names))
    except Exception as e:
        print(f"Could not load dataset ({e}). Continuing without validation.")
        return {}


def get_price(ticker):
    """Live price via yfinance; None if it fails. (BRK.B -> BRK-B)"""
    try:
        import yfinance as yf
        hist = yf.Ticker(ticker.replace(".", "-")).history(period="1d")
        if not hist.empty:
            return float(hist["Close"].iloc[-1])
    except Exception:
        pass
    return None


def ask_float(prompt):
    while True:
        try:
            value = float(input(prompt).strip())
            if value > 0:
                return value
            print("  Must be greater than 0.")
        except ValueError:
            print("  Please enter a valid number.")


def collect_positions(companies):
    portfolio = {}
    print("Enter holdings. Type 'done' as ticker when finished.\n")
    while True:
        ticker = input("Ticker (e.g. AAPL): ").strip().upper()
        if ticker == "DONE":
            break
        if companies and ticker not in companies:
            print("  Ticker not found in S&P 500 dataset. Try again.")
            continue
        if companies:
            print(f"  -> {companies[ticker]}")
        buy_price = ask_float("  Buy price: ")
        qty = ask_float("  Quantity: ")

        if ticker in portfolio:  # merge into weighted-average cost
            old = portfolio[ticker]
            total = old["qty"] + qty
            avg = (old["buy_price"] * old["qty"] + buy_price * qty) / total
            portfolio[ticker] = {"buy_price": avg, "qty": total}
        else:
            portfolio[ticker] = {"buy_price": buy_price, "qty": qty}
    return portfolio


def analyze(portfolio, companies):
    rows = []
    for ticker, pos in portfolio.items():
        price = get_price(ticker)
        if price is None:
            print(f"\nCould not fetch live price for {ticker}.")
            price = ask_float(f"  Enter current price for {ticker}: ")
        invested = pos["buy_price"] * pos["qty"]
        value = price * pos["qty"]
        gain = value - invested
        rows.append({
            "ticker": ticker,
            "company": companies.get(ticker, ""),
            "qty": pos["qty"],
            "buy_price": pos["buy_price"],
            "current_price": price,
            "invested": invested,
            "market_value": value,
            "gain_loss": gain,
            "gain_loss_pct": gain / invested * 100,
        })
    return rows


def print_report(rows):
    line = "-" * 80
    print("\n" + line)
    print(f"{'Ticker':<8}{'Qty':>8}{'Buy':>10}{'Now':>10}"
          f"{'Invested':>13}{'Value':>13}{'Gain/Loss %':>13}")
    print(line)
    for r in rows:
        print(f"{r['ticker']:<8}{r['qty']:>8.2f}{r['buy_price']:>10.2f}"
              f"{r['current_price']:>10.2f}{r['invested']:>13,.2f}"
              f"{r['market_value']:>13,.2f}{r['gain_loss_pct']:>+12.2f}%")
    print(line)
    invested = sum(r["invested"] for r in rows)
    value = sum(r["market_value"] for r in rows)
    gain = value - invested
    pct = gain / invested * 100
    print(f"Total invested : ${invested:,.2f}")
    print(f"Current value  : ${value:,.2f}")
    print(f"Total gain/loss: ${gain:+,.2f} ({pct:+.2f}%)")
    return invested, value, gain, pct


def write_summary(rows, totals):
    invested, value, gain, pct = totals
    fields = ["timestamp", "ticker", "company", "qty", "buy_price",
              "current_price", "invested", "market_value",
              "gain_loss", "gain_loss_pct"]
    is_new = not os.path.exists(OUTPUT_CSV)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(OUTPUT_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if is_new:
            writer.writeheader()
        for r in rows:
            out = {k: (round(v, 2) if isinstance(v, float) else v)
                   for k, v in r.items()}
            out["timestamp"] = stamp
            writer.writerow(out)
        writer.writerow({"timestamp": stamp, "ticker": "TOTAL",
                         "invested": round(invested, 2),
                         "market_value": round(value, 2),
                         "gain_loss": round(gain, 2),
                         "gain_loss_pct": round(pct, 2)})
    print(f"\nSummary saved to {OUTPUT_CSV}")


def show_charts(rows):
    """Save and show charts: gain/loss %, invested vs value, allocation."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("Charts skipped. Install with: pip install matplotlib")
        return
    labels = [r["ticker"] for r in rows]
    gains = [r["gain_loss_pct"] for r in rows]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.5))

    ax[0].bar(labels, gains, color=["#0a8f55" if g >= 0 else "#d03b3b" for g in gains])
    ax[0].axhline(0, color="gray", linewidth=0.8)
    ax[0].set_title("Gain/Loss % per holding")
    ax[0].set_ylabel("%")

    x = range(len(labels))
    ax[1].bar([i - 0.2 for i in x], [r["invested"] for r in rows], 0.4,
              label="Invested", color="#8aa4bf")
    ax[1].bar([i + 0.2 for i in x], [r["market_value"] for r in rows], 0.4,
              label="Current value", color="#0a7bd1")
    ax[1].set_xticks(list(x))
    ax[1].set_xticklabels(labels)
    ax[1].set_title("Invested vs current value ($)")
    ax[1].legend()

    ax[2].pie([r["market_value"] for r in rows], labels=labels, autopct="%1.1f%%")
    ax[2].set_title("Portfolio allocation")

    fig.tight_layout()
    fig.savefig("portfolio_chart.png", dpi=150)
    print("Chart saved to portfolio_chart.png")
    plt.show()


def main():
    print("=== Investment Portfolio Tracker ===\n")
    companies = load_companies()
    if companies:
        print(f"Loaded {len(companies)} S&P 500 companies.\n")
    portfolio = collect_positions(companies)
    if not portfolio:
        print("Your portfolio is empty.")
        return
    rows = analyze(portfolio, companies)
    totals = print_report(rows)
    write_summary(rows, totals)
    show_charts(rows)


if __name__ == "__main__":
    main()
