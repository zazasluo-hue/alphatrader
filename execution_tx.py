import json
from decimal import Decimal
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, TrailingStopOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce
from dotenv import load_dotenv
from risk_layer import 风控层
import os

load_dotenv()

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

TRADING = CONFIG["trading"]
RISK = CONFIG["risk"]

风控 = 风控层()

client = TradingClient(
    os.getenv("ALPACA_API_KEY"),
    os.getenv("ALPACA_SECRET_KEY"),
    paper=CONFIG["alpaca"]["paper"]
)


def 获取账户信息() -> dict:
    """获取账户净值和现金"""
    账户 = client.get_account()
    return {
        "净值": Decimal(账户.equity),
        "现金": Decimal(账户.cash),
        "买入力": Decimal(账户.buying_power),
    }


def 获取持仓数量() -> int:
    """获取当前持仓数量"""
    持仓 = client.get_all_positions()
    return len(持仓)


def 获取持仓(symbol: str):
    """获取指定标的持仓"""
    try:
        return client.get_open_position(symbol)
    except Exception:
        return None


def 执行买入(symbol: str, 股数: int, 止损价: Decimal, 仓位系数: float = 1.0) -> bool:
    """执行买入订单并设置追踪止损"""
    可以开仓, 原因 = 风控.可以开仓()
    if not 可以开仓:
        print(f"[执行] 风控拦截: {原因}")
        return False

    账户 = 获取账户信息()
    当前持仓数 = 获取持仓数量()

    if 当前持仓数 >= TRADING["max_open_positions"]:
        print(f"[执行] 持仓已满 {当前持仓数}/{TRADING['max_open_positions']}")
        return False

    现金比例 = 账户["现金"] / 账户["净值"]
    if float(现金比例) < TRADING["min_cash_pct"]:
        print(f"[执行] 现金比例不足 {float(现金比例):.1%}")
        return False

    实际股数 = max(1, int(股数 * 仓位系数))

    try:
        买入请求 = MarketOrderRequest(
            symbol=symbol,
            qty=实际股数,
            side=OrderSide.BUY,
            time_in_force=TimeInForce.DAY,
        )
        订单 = client.submit_order(买入请求)
        print(f"[执行] 买入 {symbol} x{实际股数} | 订单ID: {订单.id}")

        追踪止损请求 = TrailingStopOrderRequest(
            symbol=symbol,
            qty=实际股数,
            side=OrderSide.SELL,
            time_in_force=TimeInForce.GTC,
            trail_percent=float(RISK["trailing_stop_pct"]) * 100,
        )
        client.submit_order(追踪止损请求)
        print(f"[执行] 已设置追踪止损 {RISK['trailing_stop_pct']*100:.1f}%")

        return True

    except Exception as e:
        print(f"[执行] 买入失败: {e}")
        风控.触发冷却()
        return False


def 执行卖出(symbol: str) -> bool:
    """平仓指定标的"""
    持仓 = 获取持仓(symbol)
    if not 持仓:
        print(f"[执行] {symbol} 无持仓")
        return False

    try:
        client.close_position(symbol)
        print(f"[执行] 已平仓 {symbol}")
        return True
    except Exception as e:
        print(f"[执行] 平仓失败: {e}")
        return False


def 记录交易盈亏(盈亏金额: Decimal):
    """向风控层记录交易结果"""
    风控.记录交易结果(盈亏金额)


def 风控状态() -> dict:
    """返回当前风控状态"""
    return 风控.状态摘要()