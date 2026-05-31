import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
from zoneinfo import ZoneInfo
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import GetOrdersRequest
from alpaca.trading.enums import QueryOrderStatus
import json

with open("config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

ALPACA = CONFIG["alpaca"]
ET = ZoneInfo("America/New_York")

client = TradingClient(
    ALPACA["api_key"],
    ALPACA["secret_key"],
    paper=ALPACA["paper"]
)

st.set_page_config(
    page_title="交易系统监控面板",
    page_icon="📈",
    layout="wide"
)

st.title("📈 交易系统监控面板")
st.caption(f"更新时间: {datetime.now(ET).strftime('%Y-%m-%d %H:%M:%S')} ET")


def 获取账户():
    try:
        return client.get_account()
    except Exception as e:
        st.error(f"获取账户失败: {e}")
        return None


def 获取持仓():
    try:
        return client.get_all_positions()
    except Exception as e:
        st.error(f"获取持仓失败: {e}")
        return []


def 获取订单():
    try:
        请求 = GetOrdersRequest(status=QueryOrderStatus.ALL, limit=20)
        return client.get_orders(filter=请求)
    except Exception as e:
        st.error(f"获取订单失败: {e}")
        return []


# 账户概览
账户 = 获取账户()
if 账户:
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("账户净值", f"${float(账户.equity):,.2f}")
    with col2:
        st.metric("可用现金", f"${float(账户.cash):,.2f}")
    with col3:
        st.metric("买入力", f"${float(账户.buying_power):,.2f}")
    with col4:
        盈亏 = float(账户.equity) - float(账户.last_equity)
        st.metric("今日盈亏", f"${盈亏:,.2f}", delta=f"{盈亏:.2f}")

st.divider()

# 当前持仓
st.subheader("📊 当前持仓")
持仓列表 = 获取持仓()

if 持仓列表:
    持仓数据 = []
    for p in 持仓列表:
        持仓数据.append({
            "标的": p.symbol,
            "股数": p.qty,
            "成本价": f"${float(p.avg_entry_price):.2f}",
            "现价": f"${float(p.current_price):.2f}",
            "市值": f"${float(p.market_value):,.2f}",
            "未实现盈亏": f"${float(p.unrealized_pl):,.2f}",
            "盈亏比例": f"{float(p.unrealized_plpc)*100:.2f}%",
        })
    st.dataframe(pd.DataFrame(持仓数据), use_container_width=True)

    # 持仓饼图
    fig = go.Figure(data=[go.Pie(
        labels=[p.symbol for p in 持仓列表],
        values=[float(p.market_value) for p in 持仓列表],
        hole=0.3
    )])
    fig.update_layout(title="持仓分布", height=300)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("当前无持仓")

st.divider()

# 最近订单
st.subheader("📋 最近订单")
订单列表 = 获取订单()

if 订单列表:
    订单数据 = []
    for o in 订单列表:
        订单数据.append({
            "时间": str(o.created_at)[:19],
            "标的": o.symbol,
            "方向": "买入" if str(o.side) == "buy" else "卖出",
            "股数": o.qty,
            "状态": str(o.status),
            "成交价": f"${float(o.filled_avg_price):.2f}" if o.filled_avg_price else "-",
        })
    st.dataframe(pd.DataFrame(订单数据), use_container_width=True)
else:
    st.info("暂无订单记录")

st.divider()

# 系统配置摘要
st.subheader("⚙️ 系统配置")
col1, col2 = st.columns(2)
with col1:
    st.json({
        "模式": "模拟盘" if CONFIG["alpaca"]["paper"] else "实盘",
        "监控标的": CONFIG["trading"]["symbols"],
        "最大持仓数": CONFIG["trading"]["max_open_positions"],
        "单笔风险": f"{CONFIG['trading']['risk_per_trade_pct']*100}%",
        "每日亏损上限": f"{CONFIG['trading']['daily_loss_limit_pct']*100}%（账户净值）",
    })
with col2:
    st.json({
        "融合模式": CONFIG["fusion"]["mode"],
        "融合阈值": CONFIG["fusion"]["weighted_threshold"],
        "SuperTrend权重": CONFIG["fusion"]["strategies"]["supertrend"]["weight"],
        "VWAP权重": CONFIG["fusion"]["strategies"]["vwap_deviation"]["weight"],
        "动量权重": CONFIG["fusion"]["strategies"]["relative_momentum"]["weight"],
    })

if st.button("🔄 刷新数据"):
    st.rerun()