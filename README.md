复制以下全部内容粘贴进记事本，另存为UTF-8，然后关闭。

```markdown
# AlphaTrader v3.0 — 多策略量化交易系统

A production-ready algorithmic trading system built on Alpaca Markets, featuring a triple-alpha signal fusion engine with dynamic risk management.

---

## 系统架构

```
三角 Alpha 框架
├── SuperTrend        趋势跟踪策略 (权重 0.40)
├── VWAP Deviation    均值回归策略 (权重 0.35)
└── Relative Momentum 相对强弱策略 (权重 0.25)
         ↓
   Fusion Engine      动态权重融合
         ↓
   Regime Detector    市场状态识别
         ↓
   Risk Manager       多层风控系统
         ↓
   Execution Layer    Alpaca 实盘/模拟盘执行
```

---

## 核心功能

- **三策略信号融合**：SuperTrend + VWAP Deviation + Relative Momentum，低相关性设计
- **市场状态自适应**：自动识别强趋势/弱趋势/高波动/突破四种市场状态并动态调整权重
- **多层风控系统**：ATR动态止损 + 追踪止损 + 每日亏损上限（账户净值×2%）
- **智能过滤器**：财报日过滤 + 成交量过滤 + 交易时间过滤
- **实时监控面板**：基于 Streamlit 的可视化Dashboard
- **完整日志系统**：每日自动记录交易信号、策略贡献、盈亏归因
- **自动化控制台**：按美东交易时间自动开关系统

---

## 技术栈

- **语言**：Python 3.14
- **交易API**：Alpaca Markets (alpaca-py)
- **数据处理**：Pandas, NumPy
- **可视化**：Streamlit, Plotly
- **风控**：Python Decimal（精确计算）

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

复制 `.env.example` 为 `.env` 并填入你的 Alpaca API Key：

```bash
cp .env.example .env
```

```
ALPACA_API_KEY=your_api_key_here
ALPACA_SECRET_KEY=your_secret_key_here
ALPACA_PAPER=true
```

### 3. 启动系统

```bash
# 启动交易系统
python main.py

# 启动监控面板
python -m streamlit run dashboard.py

# 或使用控制台（推荐）
python console.py
```

---

## 文件结构

```
├── main.py               # 主程序入口
├── config.json           # 系统参数配置
├── data_layer.py         # 数据获取层
├── risk_layer.py         # 风控层
├── event_layer.py        # 策略信号层
├── regime_detector.py    # 市场状态识别
├── fusion_engine.py      # 信号融合引擎
├── execution_tx.py       # 交易执行层
├── earnings_filter.py    # 财报日过滤
├── dashboard.py          # 监控面板
├── logger.py             # 日志系统
├── console.py            # 控制台
└── logs/                 # 每日日志目录
```

---

## 风控参数

| 参数 | 值 |
|------|-----|
| 单日亏损上限 | 账户净值 × 2% |
| 单笔风险 | 账户净值 × 0.5% |
| 最大持仓数 | 3 |
| 止损方式 | 1.5倍ATR动态止损 |
| 追踪止损 | 1.5% |
| 最低现金比例 | 25% |

---

## 监控标的

30只覆盖主要行业的美股龙头，包括科技、金融、医疗、能源、消费等板块。

---

## 免责声明

本项目仅供学习和研究使用，不构成投资建议。量化交易存在风险，请在充分了解风险的前提下使用。建议先在模拟盘（Paper Trading）上充分测试后再考虑实盘。

---

## License

MIT
```

保存后告诉我，我们就可以上传GitHub了。