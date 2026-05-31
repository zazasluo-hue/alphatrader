import json
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from alpaca.trading.client import TradingClient
from dotenv import load_dotenv
import os

load_dotenv()

ET = ZoneInfo("America/New_York")

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

TRADING = CONFIG["trading"]
RISK = CONFIG["risk"]

_trading_client = TradingClient(
    os.getenv("ALPACA_API_KEY"),
    os.getenv("ALPACA_SECRET_KEY"),
    paper=CONFIG["alpaca"]["paper"]
)


def 获取账户净值() -> Decimal:
    """从Alpaca实时获取账户净值"""
    try:
        账户 = _trading_client.get_account()
        return Decimal(账户.equity)
    except Exception as e:
        print(f"[风控] 获取账户净值失败: {e}")
        return Decimal("0")


class 风控层:
    def __init__(self):
        self.今日亏损金额 = Decimal("0")
        self.今日亏损次数 = 0
        self.今日盈利次数 = 0
        self.连续亏损次数 = 0
        self.最后重置日期 = date.today()
        self.冷却到期时间 = None

        self.每日亏损上限比例 = Decimal(str(TRADING.get("daily_loss_limit_pct", 0.02)))
        self.每日亏损次数上限 = TRADING["daily_loss_count_limit"]
        self.盈利重置 = TRADING["loss_reset_on_win"]
        self.最大连续亏损 = RISK["consecutive_losses_stop"]
        self.冷却分钟 = TRADING["cool_down_minutes"]

    def 每日亏损上限(self) -> Decimal:
        """根据当前账户净值动态计算每日亏损上限"""
        净值 = 获取账户净值()
        if 净值 <= 0:
            return Decimal("100")
        return (净值 * self.每日亏损上限比例).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def 每日重置(self):
        今天 = date.today()
        if 今天 != self.最后重置日期:
            self.今日亏损金额 = Decimal("0")
            self.今日亏损次数 = 0
            self.今日盈利次数 = 0
            self.最后重置日期 = 今天
            self.冷却到期时间 = None
            print(f"[风控] 已重置每日计数 {今天}")

    def 记录交易结果(self, 盈亏金额: Decimal):
        self.每日重置()
        if 盈亏金额 < 0:
            self.今日亏损金额 += abs(盈亏金额)
            self.今日亏损次数 += 1
            self.连续亏损次数 += 1
            print(f"[风控] 亏损交易 {盈亏金额} | 今日亏损次数:{self.今日亏损次数} | 今日亏损金额:{self.今日亏损金额}")
        else:
            self.今日盈利次数 += 1
            if self.盈利重置:
                self.连续亏损次数 = 0
                self.今日亏损次数 = 0
                print(f"[风控] 盈利交易 {盈亏金额} | 已重置亏损计数")

    def 可以开仓(self) -> tuple[bool, str]:
        self.每日重置()
        now = datetime.now(ET)

        if self.冷却到期时间 and now < self.冷却到期时间:
            return False, f"冷却中，{self.冷却到期时间.strftime('%H:%M')} 后可开仓"

        上限 = self.每日亏损上限()
        if self.今日亏损金额 >= 上限:
            return False, f"今日亏损金额已达上限 ${上限}（账户净值{self.每日亏损上限比例*100:.1f}%）"

        if self.今日亏损次数 >= self.每日亏损次数上限:
            return False, f"今日亏损次数已达上限 {self.每日亏损次数上限} 次"

        if self.连续亏损次数 >= self.最大连续亏损:
            return False, f"连续亏损 {self.连续亏损次数} 次，已暂停交易"

        return True, "可以开仓"

    def 计算仓位(self, 账户净值: Decimal, 当前价格: Decimal, atr: Decimal) -> int:
        风险金额 = 账户净值 * Decimal(str(TRADING["risk_per_trade_pct"]))
        止损距离 = atr * Decimal(str(RISK["stop_loss_atr_multiplier"]))

        if 止损距离 <= 0:
            return 0

        股数 = (风险金额 / 止损距离).to_integral_value(rounding=ROUND_HALF_UP)
        最大仓位金额 = 账户净值 * Decimal(str(TRADING["max_position_pct"]))
        最大股数 = (最大仓位金额 / 当前价格).to_integral_value(rounding=ROUND_HALF_UP)

        return int(min(股数, 最大股数))

    def 计算止损价(self, 买入价: Decimal, atr: Decimal) -> Decimal:
        止损距离 = atr * Decimal(str(RISK["stop_loss_atr_multiplier"]))
        return (买入价 - 止损距离).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def 触发冷却(self):
        self.冷却到期时间 = datetime.now(ET) + timedelta(minutes=self.冷却分钟)
        print(f"[风控] 触发冷却，{self.冷却到期时间.strftime('%H:%M')} 后恢复")

    def 状态摘要(self) -> dict:
        可开仓, 原因 = self.可以开仓()
        上限 = self.每日亏损上限()
        return {
            "可以开仓": 可开仓,
            "原因": 原因,
            "今日亏损金额": str(self.今日亏损金额),
            "今日亏损上限": str(上限),
            "今日亏损次数": self.今日亏损次数,
            "连续亏损次数": self.连续亏损次数,
        }