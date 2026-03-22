"""
Market data tool using yfinance.
Returns OHLCV history, key fundamentals, and earnings info for a ticker.
NSE tickers should be suffixed with .NS (e.g. RELIANCE.NS).
"""

import yfinance as yf
import pandas as pd
from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class MarketDataInput(BaseModel):
    ticker: str = Field(
        ...,
        description=(
            "Stock ticker symbol. For Indian NSE stocks add .NS suffix "
            "(e.g. RELIANCE.NS, TCS.NS, INFY.NS). For BSE add .BO suffix."
        ),
    )
    period: str = Field(
        default="6mo",
        description="Data period: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max",
    )


class MarketDataTool(BaseTool):
    name: str = "market_data"
    description: str = (
        "Fetches OHLCV price history and key fundamental metrics (PE, PB, market cap, "
        "52-week high/low, dividend yield, analyst recommendations) for a stock ticker "
        "using yfinance. Use NSE suffix .NS for Indian stocks."
    )
    args_schema: type[BaseModel] = MarketDataInput

    def _run(self, ticker: str, period: str = "6mo") -> str:
        try:
            t = yf.Ticker(ticker)
            hist = t.history(period=period)

            if hist.empty:
                return f"No data found for ticker '{ticker}'. Ensure .NS/.BO suffix for Indian stocks."

            # Summarise OHLCV
            latest = hist.iloc[-1]
            first = hist.iloc[0]
            pct_change = ((latest["Close"] - first["Close"]) / first["Close"]) * 100

            info = t.info or {}

            lines = [
                f"## Market Data: {ticker} ({period})",
                "",
                "### Price Summary",
                f"- Current Close: ₹{latest['Close']:.2f}",
                f"- Period Change: {pct_change:.2f}%",
                f"- Period High: ₹{hist['High'].max():.2f}",
                f"- Period Low: ₹{hist['Low'].min():.2f}",
                f"- Avg Volume: {hist['Volume'].mean():,.0f}",
                "",
                "### Key Fundamentals",
                f"- Market Cap: ₹{info.get('marketCap', 'N/A'):,}"
                if isinstance(info.get("marketCap"), (int, float))
                else f"- Market Cap: {info.get('marketCap', 'N/A')}",
                f"- PE Ratio (TTM): {info.get('trailingPE', 'N/A')}",
                f"- Forward PE: {info.get('forwardPE', 'N/A')}",
                f"- PB Ratio: {info.get('priceToBook', 'N/A')}",
                f"- EPS (TTM): {info.get('trailingEps', 'N/A')}",
                f"- Dividend Yield: {info.get('dividendYield', 'N/A')}",
                f"- 52W High: ₹{info.get('fiftyTwoWeekHigh', 'N/A')}",
                f"- 52W Low: ₹{info.get('fiftyTwoWeekLow', 'N/A')}",
                f"- Beta: {info.get('beta', 'N/A')}",
                f"- Sector: {info.get('sector', 'N/A')}",
                f"- Industry: {info.get('industry', 'N/A')}",
                "",
                "### Analyst Recommendation",
                f"- Recommendation: {info.get('recommendationKey', 'N/A').upper()}",
                f"- Target Mean Price: {info.get('targetMeanPrice', 'N/A')}",
            ]

            return "\n".join(lines)

        except Exception as e:
            return f"Error fetching data for {ticker}: {e}"


class FundamentalsInput(BaseModel):
    ticker: str = Field(
        ...,
        description="Stock ticker with exchange suffix (.NS for NSE, .BO for BSE)",
    )


class FundamentalsTool(BaseTool):
    name: str = "fundamentals"
    description: str = (
        "Fetches income statement, balance sheet, and cash flow statement for a stock. "
        "Returns annual figures. Ideal for deep fundamental analysis."
    )
    args_schema: type[BaseModel] = FundamentalsInput

    def _run(self, ticker: str) -> str:
        try:
            t = yf.Ticker(ticker)

            sections: list[str] = [f"## Fundamentals: {ticker}"]

            # Income Statement
            try:
                income = t.income_stmt
                if income is not None and not income.empty:
                    latest_col = income.columns[0]
                    key_items = [
                        "Total Revenue",
                        "Gross Profit",
                        "EBITDA",
                        "Net Income",
                    ]
                    sections.append("\n### Income Statement (Latest Annual)")
                    for item in key_items:
                        if item in income.index:
                            val = income.loc[item, latest_col]
                            sections.append(
                                f"- {item}: {val:,.0f}"
                                if pd.notna(val)
                                else f"- {item}: N/A"
                            )
            except Exception:
                pass

            # Balance Sheet
            try:
                bs = t.balance_sheet
                if bs is not None and not bs.empty:
                    latest_col = bs.columns[0]
                    key_items = [
                        "Total Assets",
                        "Total Liabilities Net Minority Interest",
                        "Stockholders Equity",
                        "Total Debt",
                    ]
                    sections.append("\n### Balance Sheet (Latest Annual)")
                    for item in key_items:
                        if item in bs.index:
                            val = bs.loc[item, latest_col]
                            sections.append(
                                f"- {item}: {val:,.0f}"
                                if pd.notna(val)
                                else f"- {item}: N/A"
                            )
            except Exception:
                pass

            # Cash Flow
            try:
                cf = t.cashflow
                if cf is not None and not cf.empty:
                    latest_col = cf.columns[0]
                    key_items = [
                        "Operating Cash Flow",
                        "Free Cash Flow",
                        "Capital Expenditure",
                    ]
                    sections.append("\n### Cash Flow (Latest Annual)")
                    for item in key_items:
                        if item in cf.index:
                            val = cf.loc[item, latest_col]
                            sections.append(
                                f"- {item}: {val:,.0f}"
                                if pd.notna(val)
                                else f"- {item}: N/A"
                            )
            except Exception:
                pass

            return (
                "\n".join(sections)
                if len(sections) > 1
                else f"Could not retrieve fundamentals for {ticker}."
            )

        except Exception as e:
            return f"Error fetching fundamentals for {ticker}: {e}"
