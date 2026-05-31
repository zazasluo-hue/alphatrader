import time
import json
from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo

from data_layer import 获取标的和SPY, 获取日内K线, 计算ATR, 验证数据
from fusion_engine import 融合决策
from execution_tx import 执行买入, 获取账户信息, 获取持仓, 风控状态
from logger import 记录启动, 记录关闭, 记录信号, 记录交易, 记录风控, 每日汇总

ET = ZoneInfo("America/New_York")

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

TRADING = CONFIG["trading"]
RISK = CONFIG["risk"]

# 每日统计
今日交易次数 = 0
今日盈亏 = Decimal("0")
策略表现 = {
    "SuperTrend": {"触发次数": 0, "贡献盈亏": Decimal("0")},
    "VWAP偏离": {"触发次数": 0, "贡献盈亏": Decimal("0")},
    "相对动量": {"触发次数": 0, "贡献盈亏": Decimal("0")},
}
上次汇总日期 = None


def 是否交易时间() -> bool:
    """判断当前是否在美股核心交易时间内（避开开收盘各30分钟）"""
    now = datetime.now(ET)
    if now.weekday() >= 5:
        return False
    开始 = now.replace(hour=10, minute=0, second=0, microsecond=0)
    结束 = now.replace(hour=15, minute=30, second=0, microsecond=0)
    return 开始 <= now <= 结束


def 检查每日汇总():
    global 上次汇总日期, 今日交易次数, 今日盈亏, 策略表现
    今天 = datetime.now(ET).date()
    if 上次汇总日期 and 上次汇总日期 != 今天:
        try:
            账户 = 获取账户信息()
            每日汇总(账户["净值"], 今日盈亏, 今日交易次数, {
                k: {"触发次数": v["触发次数"], "贡献盈亏": float(v["贡献盈亏"])}
                for k, v in 策略表现.items()
            })
        except Exception as e:
            print(f"[日志] 每日汇总失败: {e}")
        今日交易次数 = 0
        今日盈亏 = Decimal("0")
        for k in 策略表现:
            策略表现[k] = {"触发次数": 0, "贡献盈亏": Decimal("0")}
    上次汇总日期 = 今天


def 处理单个标的(symbol: str):
    global 今日交易次数, 策略表现

    print(f"\n[主程序] 处理 {symbol}")

    try:
        df_日线, spy_df = 获取标的和SPY(symbol)
        df_日内 = 获取日内K线(symbol)

        if not 验证数据(df_日线) or not 验证数据(spy_df, 最少行数=20):
            print(f"[主程序] {symbol} 数据不足，跳过")
            return

        # 财报过滤
        from earnings_filter import 可以交易
        if not 可以交易(symbol):
            return
# 成交量过滤
        成交量均值 = df_日线["volume"].rolling(20).mean()
        当前成交量 = df_日线["volume"].iloc[-1]
        if 当前成交量 < 成交量均值.iloc[-1] * 0.7:
            print(f"[主程序] {symbol} 成交量不足，跳过")
            return

        决策 = 融合决策(symbol, df_日线, df_日内, spy_df)

        from event_layer import 获取所有信号
        信号列表 = 获取所有信号(symbol, df_日线, df_日内, spy_df)
        记录信号(symbol, 信号列表, 决策)

        for 信号 in 信号列表:
            策略名 = 信号["策略"]
            if 策略名 in 策略表现:
                策略表现[策略名]["触发次数"] += 1

        if not 决策["执行"]:
            print(f"[主程序] {symbol} 不满足开仓条件: {决策['原因']}")
            return

        持仓 = 获取持仓(symbol)
        if 持仓:
            print(f"[主程序] {symbol} 已有持仓，跳过")
            return

        账户 = 获取账户信息()
        atr = 计算ATR(df_日线, TRADING["supertrend_period"])
        当前atr = Decimal(str(float(atr.iloc[-1])))
        当前价格 = Decimal(str(df_日线["close"].iloc[-1]))

        from risk_layer import 风控层
        风控 = 风控层()
        股数 = 风控.计算仓位(账户["净值"], 当前价格, 当前atr)
        止损价 = 风控.计算止损价(当前价格, 当前atr)

        if 股数 <= 0:
            print(f"[主程序] {symbol} 计算股数为0，跳过")
            return

        策略贡献 = {s["策略"]: s["信心"] for s in 信号列表}

        成功 = 执行买入(symbol, 股数, 止损价, 决策["仓位系数"])

        if 成功:
            记录交易(
                symbol=symbol,
                方向="BUY",
                股数=股数,
                价格=当前价格,
                策略贡献=策略贡献,
                融合得分=决策["得分"],
                市场状态=决策.get("市场状态", "unknown")
            )
            今日交易次数 += 1

    except Exception as e:
        print(f"[主程序] {symbol} 处理异常: {e}")


def 主循环():
    记录启动("手动")
    print("=" * 50)
    print("交易系统启动")
    print(f"模式: {'模拟盘' if CONFIG['alpaca']['paper'] else '实盘'}")
    print(f"标的: {len(TRADING['symbols'])} 个")
    print("交易时间: 美东 10:00 - 15:30（已过滤开收盘各30分钟）")
    print("=" * 50)

    try:
        while True:
            now = datetime.now(ET)
            检查每日汇总()

            if not 是否交易时间():
                print(f"[主程序] {now.strftime('%H:%M')} 非交易时间，等待中...")
                time.sleep(60)
                continue

            print(f"\n[主程序] {now.strftime('%Y-%m-%d %H:%M:%S')} 开始扫描")

            风控 = 风控状态()
            if not 风控["可以开仓"]:
                记录风控(风控["原因"])
                print(f"[主程序] 风控限制: {风控['原因']}")
                time.sleep(300)
                continue

            for symbol in TRADING["symbols"]:
                处理单个标的(symbol)
                time.sleep(2)

            print(f"\n[主程序] 本轮扫描完成，等待5分钟")
            time.sleep(300)

    except KeyboardInterrupt:
        记录关闭("手动关闭")
        print("\n[主程序] 用户中断，系统退出")
    except Exception as e:
        记录关闭(f"异常退出: {e}")
        print(f"[主程序] 异常: {e}")


if __name__ == "__main__":
    主循环()