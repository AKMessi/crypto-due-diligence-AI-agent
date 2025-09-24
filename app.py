import streamlit as st
import re
import pandas as pd
import altair as alt
import json
import os
from main import create_due_diligence_agent
from langchain.callbacks.base import BaseCallbackHandler
from typing import Any

# --- Page Configuration ---
st.set_page_config(
    page_title="ChainSleuth AI Analyst",
    page_icon="🕵️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CORRECTED Custom CSS ---
st.markdown("""
<style>
    /* Professional font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    :root {
        --bg: #0b0f1a;
        --surface: #101726;
        --elev: #131d2e;
        --text: #e6edf6;
        --muted: #9fb1c6;
        --brand: #5ac8fa;
        --brand2: #7b61ff;
        --accent-pos: #16c784;
        --accent-neg: #ea3943;
        --border: #233047;
        --chip: #1b2436;
        --shadow: 0 8px 30px rgba(0,0,0,.25);
    }

    /* App background */
    .stApp, .main, .block-container {
        background: radial-gradient(1200px 600px at 10% -10%, rgba(90, 200, 250, 0.08), transparent 40%),
                    radial-gradient(1000px 500px at 110% -20%, rgba(123, 97, 255, 0.07), transparent 40%),
                    var(--bg) !important;
        color: var(--text) !important;
        font-family: 'Inter', ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, 'Helvetica Neue', Arial;
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
    }

    /* Typography */
    h1, h2, h3, h4, h5, h6 { color: var(--text) !important; letter-spacing: .2px; font-weight: 700; }
    h1 { font-size: 1.9rem; }
    h2 { font-size: 1.4rem; }
    p, li, div { color: var(--text); }
    .markdown-text-container p { color: var(--text) !important; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0c1322 0%, #0b0f1a 100%) !important;
        border-right: 1px solid var(--border);
    }
    section[data-testid="stSidebar"] * { color: var(--text) !important; }
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, var(--brand) 0%, var(--brand2) 100%);
        color: #081018;
        border: 0;
        box-shadow: 0 6px 20px rgba(90,200,250,.25);
    }
    .stButton > button:hover { filter: brightness(1.06); }

    /* Inputs */
    .stTextInput > div > div > input { background: var(--surface); border: 1px solid var(--border); color: var(--text); border-radius: 10px; }
    .stSelectbox > div > div { background: var(--surface); border: 1px solid var(--border); color: var(--text); border-radius: 10px; }

    /* Cards */
    .kpi-card {
        background: linear-gradient(180deg, rgba(26, 38, 60, .6) 0%, rgba(16, 23, 38, .6) 100%);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 16px 16px 14px 16px;
        box-shadow: var(--shadow);
    }
    .kpi-label { color: var(--muted); font-size: .85rem; }
    .kpi-value { font-size: 1.5rem; font-weight: 800; letter-spacing: .2px; }
    .kpi-chip { display: inline-block; background: var(--chip); border: 1px solid var(--border); padding: 2px 8px; border-radius: 999px; font-size: .75rem; color: var(--muted); }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] { gap: 6px; }
    .stTabs [data-baseweb="tab"] { background: var(--chip); border: 1px solid var(--border); border-radius: 10px; }

    /* Divider */
    hr { border-color: var(--border) !important; }

    /* Metric text override */
    .stMetric label, .stMetric [data-testid="stMetricValue"] { color: var(--text) !important; }

    /* Log area */
    .log-area { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 12px; box-shadow: var(--shadow); color: var(--text); }
    .log-area * { color: var(--text) !important; }
    .log-area pre { background: var(--chip) !important; border: 1px solid var(--border); border-radius: 8px; padding: 10px; }
    .log-area code { color: var(--text) !important; }

    /* Download buttons */
    .stDownloadButton > button { border-radius: 10px; border: 1px solid var(--border); background: var(--chip); color: var(--text); }
</style>
""", unsafe_allow_html=True)

# Optional light theme toggle (overrides)
if 'applied_light' not in st.session_state:
    st.session_state.applied_light = False


# --- Real-time Log Handler for Agent Feedback ---
class StreamlitLogHandler(BaseCallbackHandler):
    def __init__(self, container):
        super().__init__()
        self.container = container
        self.log_text = ""

    def on_agent_action(self, action: Any, **kwargs: Any) -> Any:
        self.log_text += f"🧠 **Thinking:** I need to use the `{action.tool}` tool with input: `{action.tool_input}`\n\n"
        self.container.markdown(f"<div class='log-area'>{self.log_text}</div>", unsafe_allow_html=True)

    def on_tool_end(self, output: str, **kwargs: Any) -> Any:
        self.log_text += f"✅ **Observation:** The tool returned:\n\n```\n{output}\n```\n\n---\n\n"
        self.container.markdown(f"<div class='log-area'>{self.log_text}</div>", unsafe_allow_html=True)


# --- Helper function to parse the final report ---

def parse_final_report(report_text):
	data = {}

	# 1) Build section markers once for precise slicing
	section_re = re.compile(r"^\s*(Section\s*\d+[^\n]*?)\s*$", re.IGNORECASE | re.MULTILINE)
	part_re = re.compile(r"^\s*(Part\s*\d+\.\d+[^\n]*?)\s*$", re.IGNORECASE | re.MULTILINE)
	markers = []
	for m in section_re.finditer(report_text):
		markers.append({ 'title': m.group(1).strip(), 'start': m.start(), 'content_start': m.end() })
	for m in part_re.finditer(report_text):
		markers.append({ 'title': m.group(1).strip(), 'start': m.start(), 'content_start': m.end() })
	markers.sort(key=lambda x: x['start'])
	for i in range(len(markers)):
		end = markers[i+1]['start'] if i+1 < len(markers) else len(report_text)
		markers[i]['end'] = end

	def extract_by_title(patterns):
		for mk in markers:
			for pat in patterns:
				if re.search(pat, mk['title'], re.IGNORECASE):
					content = report_text[mk['content_start']:mk['end']].strip()
					return content
		return None

	# 2) Try precise extraction using markers
	data['macro'] = extract_by_title([r"Section\s*1.*Macroeconomic"]) or ""
	data['executive_summary'] = extract_by_title([r"Section\s*2.*Executive\s*Summary"]) or ""
	data['overview'] = extract_by_title([r"Part\s*3\.1.*Core\s*Function", r"Overview"]) or ""
	data['security'] = extract_by_title([r"Part\s*3\.2.*Security"]) or ""
	data['market_vitals'] = extract_by_title([r"Part\s*4\.1.*Market\s*Vitals"]) or ""
	data['supply_dynamics'] = extract_by_title([r"Part\s*4\.2.*Supply"]) or ""
	data['holder_centralization'] = extract_by_title([r"Part\s*4\.3.*Holder"]) or ""
	data['deep_tokenomics'] = extract_by_title([r"Part\s*4\.4.*Deep\s*Tokenomics"]) or ""
	data['tvl_analysis'] = extract_by_title([r"Part\s*5\.1.*TVL"]) or ""
	data['financial_performance'] = extract_by_title([r"Part\s*5\.2.*Financial\s*Performance", r"Revenue"]) or ""
	data['valuation_metrics'] = extract_by_title([r"Part\s*5\.3.*Valuation"]) or ""
	data['final_asset_class'] = extract_by_title([r"Part\s*6\.1.*Asset\s*Class"]) or ""
	data['bull_case'] = extract_by_title([r"Part\s*6\.2.*Bull\s*Case"]) or ""
	data['bear_case'] = extract_by_title([r"Part\s*6\.3.*Bear\s*Case"]) or ""
	data['conclusion'] = extract_by_title([r"Part\s*6\.4.*Concluding"]) or ""

	# 3) If markers failed (no titles), fallback to tolerant regexes
	if not any(v for v in data.values()):
		fallback_patterns = {
			'macro': r"Section\s*1.*?\n([\s\S]*?)(?=\n\s*Section\s*2|$)",
			'executive_summary': r"Section\s*2.*?\n([\s\S]*?)(?=\n\s*Section\s*3|$)",
			'overview': r"Part\s*3\.1.*?\n([\s\S]*?)(?=\n\s*Part\s*3\.2|$)",
			'security': r"Part\s*3\.2.*?\n([\s\S]*?)(?=\n\s*Section\s*4|$)",
			'market_vitals': r"Part\s*4\.1.*?\n([\s\S]*?)(?=\n\s*Part\s*4\.2|$)",
			'supply_dynamics': r"Part\s*4\.2.*?\n([\s\S]*?)(?=\n\s*Part\s*4\.3|$)",
			'holder_centralization': r"Part\s*4\.3.*?\n([\s\S]*?)(?=\n\s*Part\s*4\.4|$)",
			'deep_tokenomics': r"Part\s*4\.4.*?\n([\s\S]*?)(?=\n\s*Section\s*5|$)",
			'tvl_analysis': r"Part\s*5\.1.*?\n([\s\S]*?)(?=\n\s*Part\s*5\.2|$)",
			'financial_performance': r"Part\s*5\.2.*?\n([\s\S]*?)(?=\n\s*Part\s*5\.3|$)",
			'valuation_metrics': r"Part\s*5\.3.*?\n([\s\S]*?)(?=\n\s*Section\s*6|$)",
			'final_asset_class': r"Part\s*6\.1.*?\n([\s\S]*?)(?=\n\s*Part\s*6\.2|$)",
			'bull_case': r"Part\s*6\.2.*?\n([\s\S]*?)(?=\n\s*Part\s*6\.3|$)",
			'bear_case': r"Part\s*6\.3.*?\n([\s\S]*?)(?=\n\s*Part\s*6\.4|$)",
			'conclusion': r"Part\s*6\.4.*?\n([\s\S]*?)$",
		}
		for key, pat in fallback_patterns.items():
			m = re.search(pat, report_text, re.IGNORECASE)
			if m:
				data[key] = m.group(1).strip()

	# 4) Extract specific numbers for metrics and charts (robust: supports $1.2B/$450M etc.)
	def _parse_money(s):
		m = re.search(r"\$?\s*([\d,]+(?:\.\d+)?)\s*([KMBT]?)", s, re.IGNORECASE)
		if not m:
			return None
		val = float(m.group(1).replace(',', ''))
		unit = (m.group(2) or '').upper()
		mult = {'':1, 'K':1e3, 'M':1e6, 'B':1e9, 'T':1e12}.get(unit, 1)
		return val * mult

	def _search_amount(patterns):
		for pat in patterns:
			m = re.search(pat + r"[^\n]*?\$?\s*([\d,]+(?:\.\d+)?)\s*([KMBT]?)", report_text, re.IGNORECASE)
			if m:
				val = float(m.group(1).replace(',', ''))
				unit = (m.group(2) or '').upper()
				mult = {'':1, 'K':1e3, 'M':1e6, 'B':1e9, 'T':1e12}.get(unit, 1)
				return val * mult
		return None

	# Market Cap
	mc = _search_amount([r"Market\s*Cap"])
	if mc is not None:
		data['market_cap'] = mc

	# TVL (prefer Current TVL, fallback to any TVL line)
	tvl_val = _search_amount([r"Current\s*TVL", r"\bTVL\b"])
	if tvl_val is not None:
		data['tvl'] = tvl_val

	# Revenue: annualized preferred; fallback to monthly * 12
	rev_annual = _search_amount([r"Annualized\s*Revenue"])
	if rev_annual is None:
		rev_month = _search_amount([r"Total\s*Revenue\s*\(Last\s*30\s*Days\)", r"30\s*Days\s*Revenue", r"Monthly\s*Revenue"])
		if rev_month is not None:
			rev_annual = rev_month * 12
	if rev_annual is not None:
		data['revenue'] = rev_annual

	# P/S Ratio variants: "Price to Sales", "P/S", with or without word Ratio
	ps = None
	m_ps = re.search(r"(Price\s*[-\s]*to\s*[-\s]*Sales|P\s*/\s*S)[^\n]*?([\d]+(?:\.\d+)?)", report_text, re.IGNORECASE)
	if m_ps:
		try:
			ps = float(m_ps.group(2))
		except ValueError:
			ps = None
	if ps is not None:
		data['ps_ratio'] = ps

	# 5) TVL change chips if present
	try:
		ch7 = re.search(r"(?:7\s*day|7\s*-?\s*day|7d)[^\n%]*([+\-]?\d{1,3}\.\d+)%", report_text, re.IGNORECASE)
		ch30 = re.search(r"(?:30\s*day|30\s*-?\s*day|30d)[^\n%]*([+\-]?\d{1,3}\.\d+)%", report_text, re.IGNORECASE)
		if ch7:
			data['tvl_change_7d'] = float(ch7.group(1))
		if ch30:
			data['tvl_change_30d'] = float(ch30.group(1))
	except Exception:
		pass

	# 6) Additional rich metrics parsing from narrative
	try:
		# Macro: Fed Funds, DXY, M2
		m_fed = re.search(r"Federal\s*Funds\s*Rate[^\d%]*([\d]+(?:\.[\d]+)?)%", report_text, re.IGNORECASE)
		m_dxy = re.search(r"\bDXY\b[^\d]*([\d]+(?:\.[\d]+)?)", report_text, re.IGNORECASE)
		m_m2 = re.search(r"M2\s*Money\s*Supply[^\d]*([\d,]+(?:\.[\d]+)?)\s*(Billion|Trillion)?", report_text, re.IGNORECASE)
		if m_fed: data['macro_fed_funds_rate_pct'] = float(m_fed.group(1))
		if m_dxy: data['macro_dxy_index'] = float(m_dxy.group(1))
		if m_m2:
			val = float(m_m2.group(1).replace(',', ''))
			unit = (m_m2.group(2) or '').lower()
			if unit.startswith('trillion'):
				val = val * 1e12
			else:
				val = val * 1e9
			data['macro_m2_usd'] = val

		# Market vitals
		m_price = re.search(r"trades\s*at\s*\$\s*([\d,]+(?:\.[\d]+)?)", report_text, re.IGNORECASE)
		m_vol = re.search(r"24h\s*Trading\s*Volume[^\d]*\$\s*([\d,]+(?:\.[\d]+)?)", report_text, re.IGNORECASE)
		m_vmc = re.search(r"Volume\s*to\s*Market\s*Cap\s*ratio[^\d]*([\d]+(?:\.[\d]+)?)", report_text, re.IGNORECASE)
		if m_price: data['price_usd'] = float(m_price.group(1).replace(',', ''))
		if m_vol: data['volume_24h_usd'] = float(m_vol.group(1).replace(',', ''))
		if m_vmc: data['volume_to_mcap_ratio'] = float(m_vmc.group(1))

		# Supply and circulation
		m_circ = re.search(r"circulating\s*supply[^\d]*([\d,]+)\s*token", report_text, re.IGNORECASE)
		m_total = re.search(r"total\s*supply[^\d]*([\d,]+)\s*token", report_text, re.IGNORECASE)
		m_max = re.search(r"max\s*supply[^\d]*([\d,]+)\s*token", report_text, re.IGNORECASE)
		m_circ_pct = re.search(r"([\d]+(?:\.[\d]+)?)%\s*of\s*the\s*total\s*supply\s*is\s*currently\s*in\s*circulation", report_text, re.IGNORECASE)
		if m_circ: data['circulating_supply'] = float(m_circ.group(1).replace(',', ''))
		if m_total: data['total_supply'] = float(m_total.group(1).replace(',', ''))
		if m_max: data['max_supply'] = float(m_max.group(1).replace(',', ''))
		if m_circ_pct: data['circulating_pct'] = float(m_circ_pct.group(1))

		# Holders concentration
		m_top10_tokens = re.search(r"top\s*10\s*wallets\s*hold\s*([\d,]+(?:\.[\d]+)?)\s*token", report_text, re.IGNORECASE)
		m_top10_pct = re.search(r"representing\s*([\d]+(?:\.[\d]+)?)%\s*of\s*the\s*total\s*supply", report_text, re.IGNORECASE)
		if m_top10_tokens: data['top10_tokens'] = float(m_top10_tokens.group(1).replace(',', ''))
		if m_top10_pct: data['top10_pct'] = float(m_top10_pct.group(1))

		# Tokenomics / insider allocations
		m_investor = re.search(r"(\d{1,2}\.\d{2}|\d{1,2})%\s*allocated\s*to\s*investors", report_text, re.IGNORECASE)
		m_founders = re.search(r"(\d{1,2}\.\d{2}|\d{1,2})%\s*to\s*founders/organization", report_text, re.IGNORECASE)
		m_total_insider = re.search(r"estimated\s*total\s*insider\s*allocation\s*of\s*(\d{1,2}\.\d{2}|\d{1,2})%", report_text, re.IGNORECASE)
		if m_investor: data['insider_investor_pct'] = float(m_investor.group(1))
		if m_founders: data['insider_founders_pct'] = float(m_founders.group(1))
		if m_total_insider: data['insider_total_pct'] = float(m_total_insider.group(1))

		# Revenues
		m_rev_daily = re.search(r"daily\s*revenue[^\d]*\$\s*([\d,]+(?:\.[\d]+)?)", report_text, re.IGNORECASE)
		m_rev_30d = re.search(r"last\s*30\s*days[^\d]*\$\s*([\d,]+(?:\.[\d]+)?)", report_text, re.IGNORECASE)
		m_rev_all = re.search(r"total\s*revenue\s*all-time[^\d]*\$\s*([\d,]+(?:\.[\d]+)?)", report_text, re.IGNORECASE)
		m_rev_ann = re.search(r"annualized\s*revenue[^\d]*\$\s*([\d,]+(?:\.[\d]+)?)", report_text, re.IGNORECASE)
		if m_rev_daily: data['revenue_daily'] = float(m_rev_daily.group(1).replace(',', ''))
		if m_rev_30d: data['revenue_30d'] = float(m_rev_30d.group(1).replace(',', ''))
		if m_rev_all: data['revenue_all_time'] = float(m_rev_all.group(1).replace(',', ''))
		if m_rev_ann: data['revenue'] = float(m_rev_ann.group(1).replace(',', ''))

		# Ratios explicitly given
		m_mcap_tvl = re.search(r"Market\s*Cap\s*to\s*TVL\s*Ratio[^\d]*([\d]+(?:\.[\d]+)?)", report_text, re.IGNORECASE)
		if m_mcap_tvl:
			data['marketcap_tvl_ratio'] = float(m_mcap_tvl.group(1))
	except Exception:
		pass

	return data

def heuristic_extract(report_text, label_patterns):
	for pat in label_patterns:
		m = re.search(pat, report_text, re.IGNORECASE)
		if m:
			start = m.start()
			# find next keyword or section/part marker
			next_m = re.search(r"\n\n\s*(Section\s*\d+|Part\s*\d+\.\d+|Final\s*Report|---)", report_text[m.end():], re.IGNORECASE)
			if next_m:
				end = m.end() + next_m.start()
			else:
				end = len(report_text)
			return report_text[start:end].strip()
	return None

# --- Formatting helpers ---
def _format_human_number(value, currency=False, decimals=2):
    try:
        if value is None:
            return "N/A"
        num = float(value)
        units = [(1e12, 'T'), (1e9, 'B'), (1e6, 'M'), (1e3, 'K')]
        suffix = ''
        for threshold, label in units:
            if abs(num) >= threshold:
                num = num / threshold
                suffix = label
                break
        if currency:
            return f"${num:.{decimals}f}{suffix}"
        return f"{num:.{decimals}f}{suffix}"
    except Exception:
        return "N/A"

def _kpi_card(label, value_html, chips_html=""):
    return f"<div class='kpi-card'><div class='kpi-label'>{label}</div><div class='kpi-value'>{value_html}</div>{(f"<div style='margin-top:6px'>{chips_html}</div>") if chips_html else ''}</div>"

# --- Agent Initialization with Caching ---
@st.cache_resource
def get_agent():
    return create_due_diligence_agent()

agent_executor = get_agent()

# --- Initialize Session State ---
if 'history' not in st.session_state:
    st.session_state.history = []
if 'current_report' not in st.session_state:
    st.session_state.current_report = None
HISTORY_PATH = os.path.join(os.getcwd(), "chainsleuth_history.json")

def load_history():
    try:
        if os.path.exists(HISTORY_PATH):
            with open(HISTORY_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
    except Exception:
        pass
    return []

def save_history(history_list):
    try:
        with open(HISTORY_PATH, 'w', encoding='utf-8') as f:
            json.dump(history_list, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

if not st.session_state.history:
    st.session_state.history = load_history()

# --- UI Layout ---
st.markdown("<h1 style='margin-bottom:0'>ChainSleuth: AI Crypto Due Diligence Agent 🕵️</h1>", unsafe_allow_html=True)
st.caption("Institutional-grade research, synthesized from on-chain and market data.")

st.sidebar.image("https://storage.googleapis.com/gemini-codelab-images/ChainSleuth_logo.png", width=220)
st.sidebar.markdown("### New Analysis")
theme_choice = st.sidebar.toggle("Light theme", value=False, help="Switch between dark and light themes")
with st.sidebar.form("project_form", clear_on_submit=False):
	project_name = st.text_input("Project Name", key="project_input", placeholder="e.g., Aave")
	run_button = st.form_submit_button("Run New Analysis")

st.sidebar.markdown("---")
st.sidebar.markdown("### 📜 Analysis History")
if st.session_state.history:
	search_term = st.sidebar.text_input("Search by project name", key="hist_search")
	filtered = [item for item in st.session_state.history if (search_term.lower() in item['project_name'].lower())] if search_term else st.session_state.history
	if not filtered:
		st.sidebar.caption("No matches.")
	else:
		options = [f"{i+1}. {item['project_name']}" for i, item in enumerate(filtered)]
		selected_report_str = st.sidebar.selectbox("View a previous report:", options=options, index=None)
		if selected_report_str:
			selected_index = int(selected_report_str.split('.')[0]) - 1
			st.session_state.current_report = filtered[selected_index]

	col_h1, col_h2 = st.sidebar.columns(2)
	with col_h1:
		if st.button("Clear history"):
			st.session_state.history = []
			st.session_state.current_report = None
			save_history(st.session_state.history)
			st.rerun()
	with col_h2:
		if st.session_state.current_report and st.button("Delete selected"):
			st.session_state.history = [h for h in st.session_state.history if h is not st.session_state.current_report]
			st.session_state.current_report = None
			save_history(st.session_state.history)
			st.rerun()
else:
    st.sidebar.caption("No saved analyses yet. Run your first one above.")

# Apply light theme css overrides if toggled
if theme_choice and not st.session_state.applied_light:
    st.session_state.applied_light = True
    st.markdown("""
    <style>
        :root { --bg:#f7f9fc; --surface:#ffffff; --elev:#ffffff; --text:#0f172a; --muted:#475569; --brand:#2563eb; --brand2:#7c3aed; --accent-pos:#16a34a; --accent-neg:#dc2626; --border:#e2e8f0; --chip:#f1f5f9; }
        .stApp, .main, .block-container { background: var(--bg) !important; color: var(--text) !important; }
        section[data-testid="stSidebar"] { background: #ffffff !important; }
        .stDownloadButton > button { background: var(--chip) !important; color: var(--text) !important; }
    </style>
    """, unsafe_allow_html=True)
elif not theme_choice and st.session_state.applied_light:
    st.session_state.applied_light = False


if run_button and project_name:
    st.session_state.current_report = None
    log_container = st.expander("🕵️ ChainSleuth's Live Thought Process...", expanded=True)
    log_placeholder = log_container.empty()
    log_handler = StreamlitLogHandler(log_placeholder)
    query = f"Perform a full, final due diligence report on the project: {project_name}"
    try:
        with st.spinner("Running ChainSleuth analysis... this can take a minute"):
            result = agent_executor.invoke({"input": query}, config={'callbacks': [log_handler]})
        output_text = result.get('output') if isinstance(result, dict) else None
        if not output_text or not isinstance(output_text, str):
            raise ValueError("Unexpected agent output format.")
        new_report = {'project_name': project_name, 'report_text': output_text}
        st.session_state.history.insert(0, new_report)
        st.session_state.current_report = new_report
        save_history(st.session_state.history)
        st.success("Analysis completed successfully.")
        st.rerun()
    except Exception as e:
        st.error(f"The analysis failed: {e}")
        with st.expander("Show error details"):
            st.exception(e)

# --- Display Report ---
if st.session_state.current_report:
	st.subheader(f"Analysis for: {st.session_state.current_report['project_name']}")
	parsed_data = parse_final_report(st.session_state.current_report['report_text'])

	# Heuristic backfills for sections commonly missing due to formatting variation
	if 'executive_summary' not in parsed_data or not parsed_data.get('executive_summary'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Executive\s*Summary", r"Section\s*2"])
		if guess:
			parsed_data['executive_summary'] = guess
	if 'overview' not in parsed_data or not parsed_data.get('overview'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Core\s*Function", r"Protocol\s*Overview"]) 
		if guess:
			parsed_data['overview'] = guess
	if 'security' not in parsed_data or not parsed_data.get('security'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Security", r"Audit"]) 
		if guess:
			parsed_data['security'] = guess
	if 'market_vitals' not in parsed_data or not parsed_data.get('market_vitals'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Market\s*Vitals", r"Liquidity"]) 
		if guess:
			parsed_data['market_vitals'] = guess
	if 'tvl_analysis' not in parsed_data or not parsed_data.get('tvl_analysis'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"TVL", r"Total\s*Value\s*Locked"]) 
		if guess:
			parsed_data['tvl_analysis'] = guess
	if 'financial_performance' not in parsed_data or not parsed_data.get('financial_performance'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Financial\s*Performance", r"Revenue"]) 
		if guess:
			parsed_data['financial_performance'] = guess
	if 'valuation_metrics' not in parsed_data or not parsed_data.get('valuation_metrics'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Valuation\s*Metrics", r"P/S", r"MCap/TVL"]) 
		if guess:
			parsed_data['valuation_metrics'] = guess
	if 'final_asset_class' not in parsed_data or not parsed_data.get('final_asset_class'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Asset\s*Class", r"Verdict"]) 
		if guess:
			parsed_data['final_asset_class'] = guess
	if 'bull_case' not in parsed_data or not parsed_data.get('bull_case'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Bull\s*Case"]) 
		if guess:
			parsed_data['bull_case'] = guess
	if 'bear_case' not in parsed_data or not parsed_data.get('bear_case'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Bear\s*Case"]) 
		if guess:
			parsed_data['bear_case'] = guess
	if 'conclusion' not in parsed_data or not parsed_data.get('conclusion'):
		guess = heuristic_extract(st.session_state.current_report['report_text'], [r"Concluding\s*Recommendation", r"Conclusion"]) 
		if guess:
			parsed_data['conclusion'] = guess

	# KPI row
	col1, col2, col3, col4 = st.columns(4)
	with col1:
		mcap_text = _format_human_number(parsed_data.get('market_cap'), currency=True)
		st.markdown(_kpi_card("Market Cap", mcap_text), unsafe_allow_html=True)
	with col2:
		chip_7 = parsed_data.get('tvl_change_7d')
		chip_30 = parsed_data.get('tvl_change_30d')
		chips_html = ""
		if isinstance(chip_7, (int, float)):
			color7 = '#16c784' if chip_7 >= 0 else '#ea3943'
			chips_html += f"<span class='kpi-chip' style='border-color:{color7};color:{color7}'>7d {chip_7:+.2f}%</span> "
		if isinstance(chip_30, (int, float)):
			color30 = '#16c784' if chip_30 >= 0 else '#ea3943'
			chips_html += f"<span class='kpi-chip' style='border-color:{color30};color:{color30}'>30d {chip_30:+.2f}%</span>"
		tvl_text = _format_human_number(parsed_data.get('tvl'), currency=True)
		st.markdown(_kpi_card("TVL", tvl_text, chips_html), unsafe_allow_html=True)
	with col3:
		rev_text = _format_human_number(parsed_data.get('revenue'), currency=True)
		st.markdown(_kpi_card("Annualized Revenue", rev_text), unsafe_allow_html=True)
	with col4:
		ps_ratio = parsed_data.get('ps_ratio')
		ps_render = f"{ps_ratio:.2f}" if isinstance(ps_ratio, (int, float)) else "N/A"
		st.markdown(_kpi_card("P/S Ratio", ps_render), unsafe_allow_html=True)

	# Executive summary
	if parsed_data.get('executive_summary'):
		st.markdown("#### Executive Summary")
		st.info(parsed_data.get('executive_summary', "Not available."), icon="💡")

	# Download actions
	col_d1, col_d2 = st.columns(2)
	with col_d1:
		st.download_button("Download Markdown Report", data=st.session_state.current_report['report_text'], file_name=f"{st.session_state.current_report['project_name']}_report.md")
	with col_d2:
		st.download_button("Download Parsed JSON", data=json.dumps(parsed_data, indent=2), file_name=f"{st.session_state.current_report['project_name']}_parsed.json")

	# Tabs aligning to report
	tab_macro, tab_overview, tab_onchain, tab_econ, tab_thesis, tab_raw = st.tabs([
		"🌍 Macro Env",
		"🔐 Overview & Security",
		"🧬 On-chain & Tokenomics",
		"📈 Economic Health",
		"⚖️ Final Thesis",
		"🧾 Full Report"
	])

	# Diagnostics row
	with st.expander("Parsed Section Diagnostics", expanded=False):
		sections = [
			("Macro", 'macro'),
			("Exec Summary", 'executive_summary'),
			("Overview", 'overview'),
			("Security", 'security'),
			("Market Vitals", 'market_vitals'),
			("Supply", 'supply_dynamics'),
			("Holders", 'holder_centralization'),
			("Deep Tokenomics", 'deep_tokenomics'),
			("TVL", 'tvl_analysis'),
			("Revenue", 'financial_performance'),
			("Valuation", 'valuation_metrics'),
			("Verdict", 'final_asset_class'),
			("Bull", 'bull_case'),
			("Bear", 'bear_case'),
			("Conclusion", 'conclusion'),
		]
		badges = []
		for label, key in sections:
			ok = key in parsed_data and bool(parsed_data[key])
			color = "#16c784" if ok else "#ea3943"
			badges.append(f"<span class='kpi-chip' style='margin:4px;border-color:{color};color:{color}'>{label} {'✓' if ok else '×'}</span>")
		st.markdown(" ".join(badges), unsafe_allow_html=True)

	with tab_macro:
		st.markdown(parsed_data.get('macro', '**Data unavailable.** The macro environment section was not produced by the model.'))

	with tab_overview:
		st.markdown("##### Protocol Overview")
		st.markdown(parsed_data.get('overview', '**Data unavailable.** Overview not returned.'))
		st.divider()
		st.markdown("##### Security & Audit Posture")
		st.markdown(parsed_data.get('security', '**Data unavailable.** Security posture not returned.'))

	with tab_onchain:
		st.markdown("##### Supply & Inflation Profile")
		st.markdown(parsed_data.get('supply_dynamics', '**Data unavailable.** Supply & inflation details not returned.'))
		st.divider()
		st.markdown("##### Holder Centralization")
		st.markdown(parsed_data.get('holder_centralization', '**Data unavailable.** Holder concentration not returned.'))
		st.divider()
		st.markdown("##### Deep Tokenomics")
		st.markdown(parsed_data.get('deep_tokenomics', '**Data unavailable.** Deep tokenomics not returned.'))

	with tab_econ:
		st.markdown("##### Market Vitals & Liquidity")
		st.markdown(parsed_data.get('market_vitals', '**Data unavailable.** Market vitals not returned.'))
		st.divider()
		st.markdown("##### TVL Analysis")
		st.markdown(parsed_data.get('tvl_analysis', '**Data unavailable.** TVL analysis not returned.'))
		st.divider()
		st.markdown("##### Financial Performance (Revenue)")
		st.markdown(parsed_data.get('financial_performance', '**Data unavailable.** Financial performance not returned.'))
		st.divider()
		st.markdown("##### Relative Valuation Metrics")
		st.markdown(parsed_data.get('valuation_metrics', '**Data unavailable.** Valuation metrics not returned.'))

		# Charts
		mcap = parsed_data.get('market_cap', 0) or 0
		tvl = parsed_data.get('tvl', 0) or 0
		ps_ratio = parsed_data.get('ps_ratio', None)
		colc1, colc2 = st.columns(2)
		with colc1:
			if mcap or tvl:
				chart_df = pd.DataFrame({
					"Metric": ["Market Cap", "TVL"],
					"USD": [mcap, tvl]
				})
				chart = alt.Chart(chart_df).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
					x=alt.X('Metric:N', sort=None, title=''),
					y=alt.Y('USD:Q', axis=alt.Axis(format='$~s'), title='Amount (USD)'),
					color=alt.Color('Metric:N', scale=alt.Scale(range=['#5ac8fa','#7b61ff']))
				).properties(height=260, title='Market Cap vs TVL')
				st.altair_chart(chart, use_container_width=True)
		with colc2:
			if isinstance(ps_ratio, (int, float)):
				ps_df = pd.DataFrame({"Metric": ["P/S Ratio"], "Value": [ps_ratio]})
				ps_chart = alt.Chart(ps_df).mark_bar(size=80, cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(
					x=alt.X('Metric:N', title=''),
					y=alt.Y('Value:Q', title=''),
					color=alt.value('#5ac8fa')
				).properties(height=260, title='Price-to-Sales Ratio')
				label = alt.Chart(ps_df).mark_text(dy=-10, color='#e6edf6', font='Inter', fontWeight=600).encode(
					x='Metric:N',
					y='Value:Q',
					text=alt.Text('Value:Q', format='.2f')
				)
				st.altair_chart(ps_chart + label, use_container_width=True)

		# Details tables
		with st.expander("Detailed Metrics", expanded=False):
			metrics_rows = []
			def add_row(name, key, currency=False, pct=False):
				val = parsed_data.get(key)
				if val is None:
					fmt = "N/A"
				else:
					if pct:
						fmt = f"{val:.2f}%"
					elif currency:
						fmt = _format_human_number(val, currency=True)
					else:
						fmt = _format_human_number(val)
				metrics_rows.append({"Metric": name, "Value": fmt})

			# Macro
			add_row("Fed Funds Rate", 'macro_fed_funds_rate_pct', pct=True)
			add_row("DXY Index", 'macro_dxy_index', currency=False)
			add_row("M2 Money Supply", 'macro_m2_usd', currency=True)
			# Market
			add_row("Price", 'price_usd', currency=True)
			add_row("24h Volume", 'volume_24h_usd', currency=True)
			add_row("Volume/Market Cap", 'volume_to_mcap_ratio', currency=False)
			add_row("MCap/TVL Ratio", 'marketcap_tvl_ratio', currency=False)
			# Supply
			add_row("Circulating Supply", 'circulating_supply', currency=False)
			add_row("Total Supply", 'total_supply', currency=False)
			add_row("Max Supply", 'max_supply', currency=False)
			add_row("Circulating %", 'circulating_pct', pct=True)
			# Holders
			add_row("Top 10 Holders Tokens", 'top10_tokens', currency=False)
			add_row("Top 10 Holders %", 'top10_pct', pct=True)
			# Revenues
			add_row("Revenue (Daily)", 'revenue_daily', currency=True)
			add_row("Revenue (30d)", 'revenue_30d', currency=True)
			add_row("Revenue (All-time)", 'revenue_all_time', currency=True)
			add_row("Revenue (Annualized)", 'revenue', currency=True)

			if metrics_rows:
				st.dataframe(pd.DataFrame(metrics_rows), use_container_width=True, hide_index=True)

	with tab_thesis:
		st.markdown("##### Asset Class-Specific Verdict")
		st.markdown(parsed_data.get('final_asset_class', '**Data unavailable.** Asset class verdict not returned.'))
		st.divider()
		st.markdown("##### The Bull Case")
		st.markdown(parsed_data.get('bull_case', '**Data unavailable.** Bull case not returned.'))
		st.divider()
		st.markdown("##### The Bear Case")
		st.markdown(parsed_data.get('bear_case', '**Data unavailable.** Bear case not returned.'))
		st.divider()
		st.markdown("##### Concluding Recommendation")
		st.markdown(parsed_data.get('conclusion', '**Data unavailable.** Concluding recommendation not returned.'))

	with tab_raw:
		st.markdown("###### Full Generated Report")
		st.markdown(st.session_state.current_report['report_text'])

else:
	st.info("Enter a project name in the sidebar to begin your analysis.")
	
# Footer
st.markdown("<div style='margin-top:28px;color:var(--muted);font-size:.85rem'>© "+str(pd.Timestamp.now().year)+" ChainSleuth · Built with Streamlit</div>", unsafe_allow_html=True)