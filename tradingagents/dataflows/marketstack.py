"""Marketstack API data vendor for end-of-day stock price data."""

import logging
import os
import time

import pandas as pd
import requests
from datetime import datetime

logger = logging.getLogger(__name__)

API_BASE_URL = "https://api.marketstack.com/v1"

# Rate limiter: Marketstack allows 5 requests/second.
_MIN_REQUEST_INTERVAL = 0.21  # slightly under 1/5 second
_last_request_time = 0.0


class MarketstackRateLimitError(Exception):
    """Raised when Marketstack API rate limit is exceeded."""


def get_api_key() -> str:
    """Retrieve the Marketstack API key from environment variables."""
    api_key = os.getenv("MARKETSTACK_API_KEY")
    if not api_key:
        raise ValueError("MARKETSTACK_API_KEY environment variable is not set.")
    return api_key


def _make_api_request(endpoint: str, params: dict) -> dict:
    """Make a rate-limited API request to Marketstack.

    Args:
        endpoint: API endpoint path (e.g., "eod", "intraday")
        params: Query parameters (access_key is added automatically)

    Returns:
        JSON response as dict

    Raises:
        MarketstackRateLimitError: When rate limit is exceeded
        requests.HTTPError: For other HTTP errors
    """
    global _last_request_time

    # Enforce rate limit
    elapsed = time.time() - _last_request_time
    if elapsed < _MIN_REQUEST_INTERVAL:
        time.sleep(_MIN_REQUEST_INTERVAL - elapsed)

    api_params = params.copy()
    api_params["access_key"] = get_api_key()

    url = f"{API_BASE_URL}/{endpoint}"
    response = requests.get(url, params=api_params, timeout=30)
    _last_request_time = time.time()

    # Handle HTTP 429 rate limiting
    if response.status_code == 429:
        raise MarketstackRateLimitError("Marketstack rate limit exceeded (HTTP 429)")

    response.raise_for_status()

    data = response.json()

    # Marketstack returns errors in the response body with an "error" key
    if isinstance(data, dict) and data.get("error"):
        error_info = data["error"]
        error_code = error_info.get("code", "")
        if error_code in (429, "too_many_requests", "rate_limit_reached"):
            raise MarketstackRateLimitError(
                f"Marketstack rate limit: {error_info.get('message', 'unknown')}"
            )
        raise requests.HTTPError(f"Marketstack API error: {error_info}")

    return data


def get_stock(
    symbol: str,
    start_date: str,
    end_date: str,
) -> str:
    """Get end-of-day OHLCV stock data from Marketstack.

    Args:
        symbol: Stock ticker symbol (e.g., "AAPL")
        start_date: Start date in yyyy-mm-dd format
        end_date: End date in yyyy-mm-dd format

    Returns:
        CSV string containing OHLCV data, matching the format used by
        other vendors (yfinance, alpha_vantage).
    """
    # Validate dates
    datetime.strptime(start_date, "%Y-%m-%d")
    datetime.strptime(end_date, "%Y-%m-%d")

    params = {
        "symbols": symbol.upper(),
        "date_from": start_date,
        "date_to": end_date,
    }

    data = _make_api_request("eod", params)

    records = data.get("data", [])

    if not records:
        return f"No data found for symbol '{symbol}' between {start_date} and {end_date}"

    df = pd.DataFrame(records)

    # Rename columns to match yfinance convention
    column_map = {
        "date": "Date",
        "open": "Open",
        "high": "High",
        "low": "Low",
        "close": "Close",
        "volume": "Volume",
        "adj_close": "Adj Close",
    }
    rename_dict = {k: v for k, v in column_map.items() if k in df.columns}
    df = df.rename(columns=rename_dict)

    # Sort chronologically and format dates
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.sort_values("Date")
        df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")

    # Select standard OHLCV columns
    output_cols = [
        c
        for c in ["Date", "Open", "High", "Low", "Close", "Adj Close", "Volume"]
        if c in df.columns
    ]
    df = df[output_cols]

    # Round numeric values
    for col in ["Open", "High", "Low", "Close", "Adj Close"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").round(2)

    header = f"# Stock data for {symbol.upper()} from {start_date} to {end_date}\n"
    header += f"# Total records: {len(df)}\n"
    header += f"# Source: Marketstack API\n\n"

    return header + df.to_csv(index=False)
