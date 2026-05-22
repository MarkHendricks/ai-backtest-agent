"""
Fetch OHLCV data plus close-to-close returns for a set of securities,
outputting a wide-format CSV with a (variable, security) multi-index on columns.
"""

import argparse
import os
import yfinance as yf
import pandas as pd

# --- Configuration -----------------------------------------------------------

# SECURITIES = [
#     # Technology
#     "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "INTC",
#     # Healthcare
#     "JNJ", "UNH", "PFE", "ABBV", "MRK", "TMO", "ABT", "MDT", "BMY", "AMGN",
#     # Consumer
#     "WMT", "PG", "KO", "PEP", "MCD", "HD", "NKE", "SBUX", "TGT", "COST",
#     # Energy & Industrials
#     #"XOM", "CVX", "COP", "BA", "CAT", "GE", "MMM", "HON", "UPS", "LMT",
# ]

sp500 = pd.read_csv("https://datahub.io/core/s-and-p-500-companies/r/constituents.csv")
SECURITIES = sp500["Symbol"].tolist()

DEFAULT_START = "2022-01-01"
DEFAULT_END = "2025-12-31"
DEFAULT_OUTPUT = "data.parquet"

# -----------------------------------------------------------------------------


def fetch_data(tickers: list[str], start: str, end: str) -> pd.DataFrame:
    """Download OHLCV data, add computed return, return wide DataFrame with
    (variable, security) MultiIndex columns."""
    raw = yf.download(
        tickers,
        start=start,
        end=end,
        auto_adjust=True,
        progress=False,
    )

    # yf returns a MultiIndex (field, ticker); for a single ticker it may be flat
    if not isinstance(raw.columns, pd.MultiIndex):
        raw.columns = pd.MultiIndex.from_product([raw.columns, [tickers[0]]])

    # Drop tickers with no data across all fields
    tickers_with_data = raw["Close"].dropna(axis=1, how="all").columns.tolist()
    missing = set(tickers) - set(tickers_with_data)
    if missing:
        print(f"Warning: no data returned for {missing}")
    raw = raw.loc[:, raw.columns.get_level_values(1).isin(tickers_with_data)]

    # Compute close-to-close return and append as a new top-level field
    close = raw["Close"]
    ret = close.pct_change().iloc[1:]
    raw = raw.iloc[1:]  # align index after pct_change drops first row

    ret.columns = pd.MultiIndex.from_arrays([
        ["Return"] * len(ret.columns),
        ret.columns,
    ])

    result = pd.concat([raw, ret], axis=1)
    result = result.sort_index(axis=1)  # sort by (field, ticker)
    result.index.name = "date"

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Fetch OHLCV + return data and save as wide-format CSV."
    )
    parser.add_argument("-n", default = 100, type=int, help="Number of securities")
    parser.add_argument("--start", default=DEFAULT_START, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", default=DEFAULT_END, help="End date (YYYY-MM-DD)")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Output parquet path")
    args = parser.parse_args()

    print(f"Fetching data for {len(SECURITIES)} tickers from {args.start} to {args.end}...")
    df = fetch_data(SECURITIES, args.start, args.end)
    
    # Filter down to first n tickers
    keep_tickers = df["Close"].loc[:, df["Close"].isna().sum() == 0].columns[:args.n]
    df = df.swaplevel(axis = 1).loc[:,keep_tickers].swaplevel(axis = 1)

    out_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(out_dir, exist_ok=True)

    df.to_parquet(args.output)
    print(f"Wrote {df.shape[0]:,} rows x {df.shape[1]:,} columns to {args.output}")
    print(df.iloc[:5, :6].to_string())


if __name__ == "__main__":
    main()
