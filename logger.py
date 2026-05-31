import os
import json
from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
日志目录 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")


def 今日日志路径() -> str:
    今天 = datetime.now(ET).strftime("%Y-%m-%d")
    return os.path.join(日志目录, f"{今天}.log")


def 写入日志(类型: str, 内容: str):
    os.makedirs(日志目录, exist_ok=True)
    时间戳 = datetime.now(ET).strftime("%Y-%m-%d %H:%M:%S")
    行 = f"[{时间戳} ET] [{类型}] {内容}\n"
    with open(今日日志路径(), "a", encoding="utf-8") as f:
        f.write(行)
    print(行.strip())


def 记录启动(模式: str = "手动"):
    写入日志("系统", f"交易系统启动 | 模式: {模式}")


def 记录关闭(原因: str = "手动关闭"):
    写入日志("系统", f"交易系统关闭 | 原因: {原因}")


def 记录交易(symbol: str, 方向: str, 股数: int, 价格: Decimal,
            策略贡献: dict, 融合得分: float, 市场状态: str):
    贡献文本 = " | ".join([f"{k}:{v:.2f}" for k, v in 策略贡献.items()])
    写入日志("交易", (
        f"{方向} {symbol} x{股数} @ ${价格} | "
        f"融合得分:{融合得分:.3f} | 市场状态:{市场状态} | "
        f"策略贡献 [{贡献文本}]"
    ))


def 记录风控(原因: str):
    写入日志("风控", f"触发风控: {原因}")


def 记录信号(symbol: str, 信号列表: list, 决策: dict):
    信号文本 = " | ".join([f"{s['策略']}:{s['信心']:.2f}" for s in 信号列表])
    写入日志("信号", (
        f"{symbol} | 信号:[{信号文本}] | "
        f"执行:{决策.get('执行')} | 得分:{决策.get('得分', 0):.3f}"
    ))


def 记录盈亏(symbol: str, 盈亏金额: Decimal, 持有天数: int = 0):
    方向 = "盈利" if 盈亏金额 >= 0 else "亏损"
    写入日志("盈亏", f"{symbol} {方向} ${abs(盈亏金额):.2f} | 持有{持有天数}天")


def 每日汇总(账户净值: Decimal, 今日盈亏: Decimal, 交易次数: int,
            策略表现: dict):
    写入日志("汇总", "=" * 40)
    写入日志("汇总", f"账户净值: ${账户净值:.2f} | 今日盈亏: ${今日盈亏:.2f} | 交易次数: {交易次数}")
    for 策略, 数据 in 策略表现.items():
        写入日志("汇总", (
            f"策略[{策略}] | "
            f"触发:{数据.get('触发次数', 0)}次 | "
            f"贡献盈亏:${数据.get('贡献盈亏', 0):.2f}"
        ))
    写入日志("汇总", "=" * 40)