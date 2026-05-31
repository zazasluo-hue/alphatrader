import json
from regime_detector import 获取动态权重, 检测市场状态

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

FUSION = CONFIG["fusion"]


def 计算融合得分(信号列表: list, 市场状态: str) -> dict:
    """
    融合三个策略的信号
    - 根据市场状态动态调整权重
    - 假共识检测已移除（趋势+回归同时看多是好买点）
    """
    if not 信号列表:
        return {"执行": False, "得分": 0.0, "仓位系数": 0.0, "原因": "无信号"}

    动态权重 = 获取动态权重(市场状态)

    权重映射 = {
        "SuperTrend": 动态权重.get("supertrend", 0.40),
        "VWAP偏离": 动态权重.get("vwap_deviation", 0.35),
        "相对动量": 动态权重.get("relative_momentum", 0.25),
    }

    加权得分 = 0.0
    总权重 = 0.0
    买入信号数 = 0

    for 信号 in 信号列表:
        策略名 = 信号["策略"]
        方向 = 信号["方向"]
        信心 = 信号["信心"]
        权重 = 权重映射.get(策略名, 0.25)

        if 方向 == "BUY":
            加权得分 += 信心 * 权重
            总权重 += 权重
            买入信号数 += 1

    if 总权重 == 0:
        return {"执行": False, "得分": 0.0, "仓位系数": 0.0, "原因": "无买入信号"}

    最终得分 = 加权得分 / 总权重
    阈值 = FUSION["weighted_threshold"]

    if 最终得分 >= 阈值:
        return {
            "执行": True,
            "得分": round(最终得分, 4),
            "仓位系数": 1.0,
            "买入信号数": 买入信号数,
            "市场状态": 市场状态,
            "原因": f"得分 {最终得分:.2f} 超过阈值 {阈值}",
        }
    else:
        return {
            "执行": False,
            "得分": round(最终得分, 4),
            "仓位系数": 0.0,
            "原因": f"得分 {最终得分:.2f} 未达阈值 {阈值}",
        }


def 融合决策(symbol: str, df_日线, df_日内, spy_df) -> dict:
    """完整融合流程：检测市场状态 → 获取信号 → 计算得分"""
    from event_layer import 获取所有信号

    市场状态 = 检测市场状态(df_日线)
    信号列表 = 获取所有信号(symbol, df_日线, df_日内, spy_df)

    print(f"[融合] {symbol} | 市场状态: {市场状态} | 信号数: {len(信号列表)}")

    结果 = 计算融合得分(信号列表, 市场状态)
    结果["symbol"] = symbol
    结果["市场状态"] = 市场状态

    return 结果