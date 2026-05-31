import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import urllib.request

ET = ZoneInfo("America/New_York")


def 获取财报日(symbol: str) -> list:
    """
    从 Yahoo Finance 获取财报日期
    返回未来和过去30天内的财报日期列表
    """
    try:
        url = f"https://query1.finance.yahoo.com/v10/finance/quoteSummary/{symbol}?modules=calendarEvents"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())

        事件 = data["quoteSummary"]["result"][0]["calendarEvents"]
        财报日期列表 = []

        if "earnings" in 事件 and "earningsDate" in 事件["earnings"]:
            for 日期信息 in 事件["earnings"]["earningsDate"]:
                时间戳 = 日期信息.get("raw", 0)
                if 时间戳:
                    日期 = datetime.fromtimestamp(时间戳, ET).date()
                    财报日期列表.append(日期)

        return 财报日期列表

    except Exception as e:
        print(f"[财报过滤] {symbol} 获取财报日期失败: {e}")
        return []


def 是否财报窗口(symbol: str, 禁止天数: int = 2) -> bool:
    """
    判断当前是否在财报窗口内
    财报前1天、财报当天、财报后1天 → 禁止交易
    """
    今天 = datetime.now(ET).date()
    财报日期列表 = 获取财报日(symbol)

    for 财报日 in 财报日期列表:
        距离天数 = abs((今天 - 财报日).days)
        if 距离天数 <= 禁止天数:
            print(f"[财报过滤] {symbol} 距财报 {财报日} 仅 {距离天数} 天，跳过")
            return True

    return False


def 可以交易(symbol: str) -> bool:
    """返回 True 表示可以交易，False 表示财报窗口内禁止交易"""
    return not 是否财报窗口(symbol)