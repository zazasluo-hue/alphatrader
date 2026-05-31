import pandas as pd
import numpy as np
from decimal import Decimal
from data_layer import 计算ATR
import json

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

TRADING = CONFIG["trading"]


def supertrend信号(df: pd.DataFrame) -> dict | None:
    """
    SuperTrend 趋势跟踪
    趋势向上且发生翻转时买入
    """
    周期 = TRADING["supertrend_period"]
    乘数 = TRADING["supertrend_multiplier"]

    if len(df) < 周期 + 5:
        return None

    high = df["high"]
    low = df["low"]
    close = df["close"]
    hl2 = (high + low) / 2
    atr = 计算ATR(df, 周期)

    上轨 = hl2 + 乘数 * atr
    下轨 = hl2 - 乘数 * atr

    趋势向上 = close > 下轨.shift(1)

    当前趋势 = 趋势向上.iloc[-1]
    前一趋势 = 趋势向上.iloc[-2]

    if 当前趋势 and not 前一趋势:
        return {"策略": "SuperTrend", "方向": "BUY", "信心": 0.70}

    if 当前趋势:
        return {"策略": "SuperTrend", "方向": "HOLD", "信心": 0.55}

    return None


def vwap偏离信号(df_日内: pd.DataFrame, df_日线: pd.DataFrame) -> dict | None:
    """
    VWAP 偏离回归
    价格低于VWAP超过阈值 + 成交量萎缩 + 趋势方向过滤
    """
    阈值 = TRADING["vwap_deviation_threshold"]
    趋势过滤 = TRADING.get("vwap_trend_filter", True)

    if len(df_日内) < 10:
        return None

    典型价格 = (df_日内["high"] + df_日内["low"] + df_日内["close"]) / 3
    累计金额 = (典型价格 * df_日内["volume"]).cumsum()
    累计成交量 = df_日内["volume"].cumsum()
    vwap = 累计金额 / 累计成交量

    当前价格 = df_日内["close"].iloc[-1]
    当前vwap = vwap.iloc[-1]
    偏离度 = (当前价格 - 当前vwap) / 当前vwap

    成交量均值 = df_日内["volume"].rolling(20).mean()
    成交量萎缩 = df_日内["volume"].iloc[-1] < 成交量均值.iloc[-1] * 0.8

    if 趋势过滤 and len(df_日线) >= 20:
        均线20 = df_日线["close"].rolling(20).mean()
        if 当前价格 < 均线20.iloc[-1] * 0.97:
            return None

    if 偏离度 < -阈值 and 成交量萎缩:
        信心 = min(0.5 + abs(偏离度) * 10, 0.85)
        return {"策略": "VWAP偏离", "方向": "BUY", "信心": 信心}

    return None


def 相对动量信号(df: pd.DataFrame, spy_df: pd.DataFrame) -> dict | None:
    """
    相对动量
    标的收益超过SPY且差值达到最小阈值
    """
    周期 = TRADING["momentum_period"]
    最小阈值 = TRADING.get("momentum_min_threshold", 0.005)

    if len(df) < 周期 or len(spy_df) < 周期:
        return None

    标的收益 = (df["close"].iloc[-1] - df["close"].iloc[-周期]) / df["close"].iloc[-周期]
    spy收益 = (spy_df["close"].iloc[-1] - spy_df["close"].iloc[-周期]) / spy_df["close"].iloc[-周期]

    相对强度 = 标的收益 - spy收益

    if 相对强度 > 最小阈值:
        信心 = 0.5 + min(相对强度 * 5, 0.35)
        return {"策略": "相对动量", "方向": "BUY", "信心": 信心}

    return None


def 获取所有信号(symbol: str, df_日线: pd.DataFrame, df_日内: pd.DataFrame, spy_df: pd.DataFrame) -> list:
    """汇总三个策略的信号"""
    信号列表 = []

    s1 = supertrend信号(df_日线)
    if s1:
        信号列表.append(s1)

    s2 = vwap偏离信号(df_日内, df_日线)
    if s2:
        信号列表.append(s2)

    s3 = 相对动量信号(df_日线, spy_df)
    if s3:
        信号列表.append(s3)

    return 信号列表