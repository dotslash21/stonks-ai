"""
Technical analysis tool using pandas-ta.
Computes RSI, MACD, EMA (20/50/200), Bollinger Bands, ATR, and Stochastic for a ticker.
"""

import yfinance as yf
import pandas_ta as ta
from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class TechnicalInput(BaseModel):
    ticker: str = Field(
        ...,
        description="Stock ticker symbol with exchange suffix (.NS for NSE, .BO for BSE)",
    )
    period: str = Field(
        default="1y",
        description="Lookback period for OHLCV data: 3mo, 6mo, 1y, 2y",
    )


class TechnicalAnalysisTool(BaseTool):
    name: str = "technical_analysis"
    description: str = (
        "Computes key technical indicators (RSI, MACD, EMA 20/50/200, Bollinger Bands, ATR, "
        "Stochastic) for a stock using pandas-ta. Returns a concise markdown summary of the "
        "current technical setup and trend strength — suitable for swing and intraday decisions."
    )
    args_schema: type[BaseModel] = TechnicalInput

    def _run(self, ticker: str, period: str = "1y") -> str:
        try:
            df = yf.download(ticker, period=period, progress=False, auto_adjust=True)

            if df.empty:
                return f"No OHLCV data found for '{ticker}'."

            # Flatten MultiIndex columns from yfinance (can occur with single tickers too)
            if isinstance(df.columns, type(df.columns)) and hasattr(
                df.columns, "get_level_values"
            ):
                try:
                    df.columns = df.columns.get_level_values(0)
                except Exception:
                    pass

            close = df["Close"]
            high = df["High"]
            low = df["Low"]

            # ── Indicators ──────────────────────────────────────────────────────
            rsi_series = ta.rsi(close, length=14)
            rsi = (
                float(rsi_series.iloc[-1])
                if rsi_series is not None and not rsi_series.empty
                else None
            )

            macd_df = ta.macd(close)
            macd_val = macd_hist = macd_signal = None
            if macd_df is not None and not macd_df.empty:
                macd_val = float(macd_df.iloc[-1, 0])  # MACD_12_26_9
                macd_hist = float(macd_df.iloc[-1, 1])  # MACDh_12_26_9
                macd_signal = float(macd_df.iloc[-1, 2])  # MACDs_12_26_9

            ema20 = ta.ema(close, length=20)
            ema50 = ta.ema(close, length=50)
            ema200 = ta.ema(close, length=200)

            bb_df = ta.bbands(close, length=20, std=2)
            bb_upper = bb_lower = bb_mid = None
            if bb_df is not None and not bb_df.empty:
                bb_lower = float(bb_df.iloc[-1, 0])
                bb_mid = float(bb_df.iloc[-1, 1])
                bb_upper = float(bb_df.iloc[-1, 2])

            atr_series = ta.atr(high, low, close, length=14)
            atr = (
                float(atr_series.iloc[-1])
                if atr_series is not None and not atr_series.empty
                else None
            )

            stoch_df = ta.stoch(high, low, close)
            stoch_k = stoch_d = None
            if stoch_df is not None and not stoch_df.empty:
                stoch_k = float(stoch_df.iloc[-1, 0])
                stoch_d = float(stoch_df.iloc[-1, 1])

            latest_close = float(close.iloc[-1])

            # ── Trend interpretation ─────────────────────────────────────────────
            def _trend(ema_series) -> str:
                if ema_series is None or ema_series.empty:
                    return "N/A"
                val = float(ema_series.iloc[-1])
                return (
                    f"₹{val:.2f} — {'Above ✅' if latest_close > val else 'Below ❌'}"
                )

            rsi_signal = (
                (
                    "Overbought (>70) 🔴"
                    if rsi and rsi > 70
                    else "Oversold (<30) 🟢"
                    if rsi and rsi < 30
                    else "Neutral ⚪"
                )
                if rsi
                else "N/A"
            )

            macd_signal_txt = (
                "Bullish (MACD > Signal) 🟢"
                if macd_val and macd_signal and macd_val > macd_signal
                else "Bearish (MACD < Signal) 🔴"
            )

            lines = [
                f"## Technical Analysis: {ticker}",
                f"- Latest Close: ₹{latest_close:.2f}",
                "",
                "### Momentum",
                f"- RSI (14): {rsi:.2f} → {rsi_signal}" if rsi else "- RSI: N/A",
                f"- Stochastic %K / %D: {stoch_k:.2f} / {stoch_d:.2f}"
                if stoch_k
                else "- Stochastic: N/A",
                "",
                "### Trend (EMA)",
                f"- EMA 20:  {_trend(ema20)}",
                f"- EMA 50:  {_trend(ema50)}",
                f"- EMA 200: {_trend(ema200)}",
                "",
                "### MACD (12, 26, 9)",
                f"- MACD: {macd_val:.4f}  |  Signal: {macd_signal:.4f}  |  Histogram: {macd_hist:.4f}"
                if macd_val
                else "- MACD: N/A",
                f"- Signal: {macd_signal_txt}",
                "",
                "### Volatility",
                f"- ATR (14): ₹{atr:.2f}" if atr else "- ATR: N/A",
                f"- Bollinger Bands: Upper ₹{bb_upper:.2f} | Mid ₹{bb_mid:.2f} | Lower ₹{bb_lower:.2f}"
                if bb_upper
                else "- Bollinger Bands: N/A",
            ]

            return "\n".join(lines)

        except Exception as e:
            return f"Error computing technical indicators for {ticker}: {e}"
