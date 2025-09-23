# ChainSleuth 🕵️

**Your AI-Powered Crypto Due Diligence Analyst**

Stop wasting hours jumping between Etherscan, CoinGecko, DeFiLlama, Twitter, and whitepapers. **ChainSleuth** is an institutional-grade AI agent that performs comprehensive, multi-faceted due diligence on any crypto project in **minutes, not days**.

This isn’t just another data dashboard. ChainSleuth acts as an **autonomous analyst**, leveraging professional APIs + advanced reasoning (Google Gemini Pro) to synthesize complex data into a **clear, actionable investment memorandum**. Built for investors, analysts, and builders who want hedge-fund-level insights without hedge-fund overhead.

---

## 🚀 Features

🔎 **360° Due Diligence Analysis**

### 🏛️ Macroeconomic Context
- **Market Environment Analysis**: Interest rates, DXY, M2 supply → risk-on / risk-off context.

### 📈 Quantitative & Financial Analysis
- **Core Market Data**: Real-time price, market cap, volume.
- **Economic Health (TVL)**: Pulls TVL + growth trends from DeFiLlama.
- **Financial Performance**: Protocol revenue → business model sustainability.
- **Valuation Ratios**: P/S Ratio, Market Cap-to-TVL Ratio.

### 🔗 On-Chain & Tokenomic Forensics
- **Deep Tokenomics**: Allocation breakdowns + vesting schedules.
- **Holder Concentration**: On-chain whale analysis via Dune Sim API.
- **Supply Dynamics**: Circulating vs. max supply (inflation risk).

### 📝 Qualitative & Narrative Analysis
- **Use Case & Value Proposition**: AI-powered summaries of project purpose.
- **Security Posture**: Auto-search audit reports & critical findings.
- **Social Sentiment**: Real-time analysis via Santiment, LunarCrush, CryptoCompare.

### ✨ User Experience
- **Interactive Dashboard**: Clean Streamlit UI.
- **Live Agent Log**: See the agent’s reasoning as it works.
- **Analysis History**: Auto-saved reports for easy reference.

---

## 🛠️ Tech Stack

**Backend & Agent Logic**
- Python
- LangChain (AI agent framework)
- Google Gemini 2.5 Pro (reasoning engine)

**Data APIs**
- CoinGecko → Market Data
- DeFiLlama → TVL
- Dune Sim → On-chain holders
- Messari → Tokenomics & financials
- FRED → Macroeconomic indicators
- Santiment / LunarCrush / CryptoCompare → Social sentiment
- Tavily → Web search

**Frontend**
- Streamlit (dashboard)
- Pandas + Altair (data processing + viz)

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.10+
- Git

### 2. Clone Repository
```bash
git clone https://github.com/AKMessi/crypto-due-diligence-AI-agent.git
cd chainsleuth
```

### 3. Set Up Virtual Environment
```bash
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Configure API Keys
- Copy `.env.example` → `.env`
- Add your keys (Google, Dune, Messari, FRED, etc.)

### 6. Run the App
```bash
streamlit run app.py
```
- Open browser → Start your first analysis.

---

## 💡 How to Use
1. Open web app.
2. Enter any crypto project name (e.g. `Chainlink`, `Lido`, `Pendle`).
3. Click **Run New Analysis**.
4. Watch the **live reasoning log**.
5. Explore the multi-tab **final report**.
6. Access past analyses via **Analysis History**.

---

## 🗺️ Roadmap
- **Advanced On-Chain Intelligence**: Glassnode-style metrics (MVRV, SOPR, HODL Waves).
- **Proactive Monitoring**: Portfolio alerts for key events.
- **Full Multi-Chain Support**: Beyond EVM ecosystems.

Contributions welcome! Open an issue or PR 🚀

---

## 📜 License
MIT License – feel free to use, fork, and contribute.

---

### ⭐ If you find this useful, give it a star on GitHub!
