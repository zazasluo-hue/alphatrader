import pandas as pd
import numpy as np
from data_layer import 计算ATR
import json

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

REGIME_CONFIG = CONFIG["regime"]


def 计算ADX(df: pd.DataFrame, 周期: int = 14) -> float:
    """计算平均趋向指标 ADX"""
    high = df["high"]
    low = df["low"]
    close = df["close"]

    上涨动向 = high.diff()
    下跌动向 = -low.diff()

    正向动向 = pd.Series(np.where(
        (上涨动向 > 下跌动向) & (上涨动向 > 0), 上涨动向, 0
    ), index=df.index)

    负向动向 = pd.Series(np.where(
        (下跌动向 > 上涨动向) & (下跌动向 > 0), 下跌动向, 0
    ), index=df.index)

    atr = 计算ATR(df, 周期)

    正向指标 = (正向动向.rolling(周期).mean() / atr * 100)
    负向指标 = (负向动向.rolling(周期).mean() / atr * 100)

    dx = (abs(正向指标 - 负向指标) / (正向指标 + 负向指标) * 100).fillna(0)
    adx = dx.rolling(周期).mean()

    return float(adx.iloc[-1]) if not pd.isna(adx.iloc[-1]) else 0.0


def 检测市场状态(df: pd.DataFrame) -> str:
    """
    识别当前市场状态
    返回: strong_trend / weak_trend / high_volatility / breakout / unknown
    """
    if len(df) < 30:
        return "unknown"

    try:
        atr = 计算ATR(df, 10)
        atr均值 = atr.rolling(20).mean()
        当前atr = float(atr.iloc[-1])
        均值atr = float(atr均值.iloc[-1])

        adx = 计算ADX(df)

        近期最高 = df["high"].rolling(20).max()
        当前收盘 = df["close"].iloc[-1]
        成交量均值 = df["volume"].rolling(20).mean()
        当前成交量 = df["volume"].iloc[-1]

        是否创新高 = 当前收盘 >= float(近期最高.iloc[-1]) * 0.99
        是否放量 = 当前成交量 > float(成交量均值.iloc[-1]) * 1.3
        是否高波动 = 当前atr > 均值atr * 1.2

        if 是否创新高 and 是否放量:
            return "breakout"

        if adx > 25 and not 是否高波动:
            return "strong_trend"

        if 是否高波动:
            return "high_volatility"

        if adx < 20:
            return "weak_trend"

        return "unknown"

    except Exception as e:
        print(f"[Regime] 检测失败: {e}")
        return "unknown"


def 获取动态权重(市场状态: str) -> dict:
    """根据市场状态返回对应的策略权重"""
    权重配置 = REGIME_CONFIG["weights"]

    if 市场状态 in 权重配置:
        return 权重配置[市场状态]

    return 权重配置["unknown"]


def 状态描述(市场状态: str) -> str:
    描述映射 = {
        "strong_trend": "强趋势市场 - 偏重SuperTrend",
        "weak_trend": "弱趋势市场 - 偏重VWAP回归",
        "high_volatility": "高波动市场 - 偏重相对动量",
        "breakout": "突破市场 - 均衡偏趋势",
        "unknown": "未知状态 - 使用默认权重",
    }
    return 描述映射.get(市场状态, "未知状态")