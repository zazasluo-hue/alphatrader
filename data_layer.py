import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from dotenv import load_dotenv
import os
import json

load_dotenv()

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

API_KEY = os.getenv("ALPACA_API_KEY")
SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")

ET = ZoneInfo("America/New_York")

client = StockHistoricalDataClient(API_KEY, SECRET_KEY)


def 获取K线(symbol: str, 天数: int = 60) -> pd.DataFrame:
    """获取指定标的的历史K线数据"""
    结束时间 = datetime.now(ET)
    开始时间 = 结束时间 - timedelta(days=天数)

    请求 = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=TimeFrame.Day,
        start=开始时间,
        end=结束时间,
    )

    bars = client.get_stock_bars(请求)
    df = bars.df

    if isinstance(df.index, pd.MultiIndex):
        df = df.xs(symbol, level=0)

    df = df.rename(columns={
        "open": "open",
        "high": "high",
        "low": "low",
        "close": "close",
        "volume": "volume"
    })

    df = df[["open", "high", "low", "close", "volume"]].copy()
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()

    return df


def 获取标的和SPY(symbol: str, 天数: int = 60):
    """同时获取标的和SPY数据，返回 (标的df, spy_df)"""
    标的df = 获取K线(symbol, 天数)
    spy_df = 获取K线("SPY", 天数)
    return 标的df, spy_df


def 获取日内K线(symbol: str) -> pd.DataFrame:
    """获取今日分钟级K线用于VWAP计算"""
    结束时间 = datetime.now(ET)
    开始时间 = 结束时间.replace(hour=9, minute=30, second=0, microsecond=0)

    请求 = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=TimeFrame.Minute,
        start=开始时间,
        end=结束时间,
    )

    bars = client.get_stock_bars(请求)
    df = bars.df

    if isinstance(df.index, pd.MultiIndex):
        df = df.xs(symbol, level=0)

    df = df[["open", "high", "low", "close", "volume"]].copy()
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()

    return df


def 计算ATR(df: pd.DataFrame, 周期: int = 10) -> pd.Series:
    """计算平均真实波幅 ATR"""
    high = df["high"]
    low = df["low"]
    close = df["close"]

    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()

    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=周期).mean()

    return atr


def 验证数据(df: pd.DataFrame, 最少行数: int = 30) -> bool:
    """验证数据是否足够"""
    if df is None or len(df) < 最少行数:
        return False
    if df[["open", "high", "low", "close", "volume"]].isnull().any().any():
        return False
    return True