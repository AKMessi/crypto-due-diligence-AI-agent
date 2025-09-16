# app.py
import streamlit as st
import re
import pandas as pd
from main import create_due_diligence_agent
from langchain.callbacks.base import BaseCallbackHandler
from typing import Any, Dict, List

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
    .stButton>button {
        background-color: #4CAF50;
        color: white;
    }
    .stMetric {
        background-color: #2E2E2E;
        border-radius: 10px;
        padding: 15px;
    }
    /* This new, more specific CSS will fix the unreadable text */
    .stMetric label, .stMetric [data-testid="stMetricValue"] {
        color: white !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #F0F2F6;
        border-radius: 4px 4px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)


# --- Real-time Log Handler for Agent Feedback ---
class StreamlitLogHandler(BaseCallbackHandler):
    def __init__(self, container):
        super().__init__()
        self.container = container
        self.log_text = ""

    def on_agent_action(self, action: Any, **kwargs: Any) -> Any:
        tool_name = action.tool
        tool_input = action.tool_input
        self.log_text += f"🧠 **Thinking:** I need to use the `{tool_name}` tool with input: `{tool_input}`\n\n"
        self.container.markdown(self.log_text)

    def on_tool_end(self, output: str, **kwargs: Any) -> Any:
        self.log_text += f"✅ **Observation:** The tool returned:\n\n```\n{output}\n```\n\n---\n\n"
        self.container.markdown(self.log_text)


# --- Helper function to parse the final report ---
def parse_final_report(report_text):
    data = {}
    sections = {
        'executive_summary': r"Section 1: Executive Summary\n(.*?)\n\nSection 2:",
        'overview': r"Part 2\.1: Core Function and Utility\n(.*?)\n\nPart 2\.2:",
        'security': r"Part 2\.2: Security and Audit Posture\n(.*?)\n\nSection 3:",
        'market_vitals': r"Part 3\.1: Market Vitals and Liquidity\n(.*?)\n\nPart 3\.2:",
        'supply_dynamics': r"Part 3\.2: Supply and Inflation Profile\n(.*?)\n\nPart 3\.3:",
        'holder_centralization': r"Part 3\.3: Holder Centralization and Governance Risk\n(.*?)\n\nSection 4:",
        'tvl_analysis': r"Part 4\.1: Capital Inflow and Protocol Trust\n(.*?)\n\nPart 4\.2:",
        'financial_performance': r"Part 4\.2: Financial Performance and Business Model\n(.*?)\n\nPart 4\.3:",
        'valuation_metrics': r"Part 4\.3: Relative Valuation Metrics\n(.*?)\n\nSection 5:",
        'bull_case': r"Part 5\.1: The Bull Case\n(.*?)\n\nPart 5\.2:",
        'bear_case': r"Part 5\.2: The Bear Case\n(.*?)\n\nPart 5\.3:",
        'conclusion': r"Part 5\.3: Concluding Recommendation\n(.*?)$"
    }
    for key, pattern in sections.items():
        match = re.search(pattern, report_text, re.DOTALL)
        if match: data[key] = match.group(1).strip()
    try:
        data['market_cap'] = float(re.search(r"Market Cap: \$([\d,]+\.\d+)", report_text).group(1).replace(',', ''))
        data['tvl'] = float(re.search(r"Current Total Value Locked \(TVL\): \$([\d,]+\.\d+)", report_text).group(1).replace(',', ''))
        data['revenue'] = float(re.search(r"Annualized Revenue \(Estimate\): \$([\d,]+\.\d+)", report_text).group(1).replace(',', ''))
        data['ps_ratio'] = float(re.search(r"Price-to-Sales Ratio: ([\d\.]+)", report_text).group(1))
    except (AttributeError, ValueError):
        data['market_cap'], data['tvl'], data['revenue'], data['ps_ratio'] = 0, 0, 0, 0
    return data


# --- Agent Initialization with Caching ---
@st.cache_resource
def get_agent():
    return create_due_diligence_agent()

agent_executor = get_agent()

# --- Initialize Session State for History ---
if 'history' not in st.session_state:
    st.session_state.history = []
if 'current_report' not in st.session_state:
    st.session_state.current_report = None


# --- Sidebar for Input and History ---
with st.sidebar:
    st.image("https://storage.googleapis.com/gemini-codelab-images/ChainSleuth_logo.png", width=250)
    st.markdown("# ChainSleuth AI Analyst")
    
    project_name = st.text_input("Enter Project Name", key="project_input", placeholder="e.g., Aave, Uniswap")
    
    run_button = st.button("Run New Analysis", type="primary")

    st.divider()

    st.markdown("### 📜 Analysis History")
    if st.session_state.history:
        history_options = [f"{i+1}. {item['project_name']}" for i, item in enumerate(st.session_state.history)]
        selected_report_str = st.selectbox("View a previous report:", options=history_options, index=None)
        
        if selected_report_str:
            selected_index = int(selected_report_str.split('.')[0]) - 1
            st.session_state.current_report = st.session_state.history[selected_index]

        if st.button("Clear History"):
            st.session_state.history = []
            st.session_state.current_report = None
            st.rerun()
    else:
        st.info("No reports in history yet.")


# --- Main Page Logic ---
if run_button and project_name:
    st.session_state.current_report = None
    
    log_container = st.expander("🕵️ ChainSleuth's Live Thought Process...", expanded=True)
    # This needs a container with a key to be stable inside the expander
    log_placeholder = log_container.empty()
    log_handler = StreamlitLogHandler(log_placeholder)
    
    query = f"Perform a full, final due diligence report on the project: {project_name}"
    result = agent_executor.invoke({"input": query}, config={'callbacks': [log_handler]})
    
    new_report = {'project_name': project_name, 'report_text': result['output']}
    st.session_state.history.insert(0, new_report)
    st.session_state.current_report = new_report
    st.rerun()

# Display the selected or newly generated report
if st.session_state.current_report:
    st.header(f"Analysis for: {st.session_state.current_report['project_name']}")
    parsed_data = parse_final_report(st.session_state.current_report['report_text'])
    
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Executive Summary & Vitals", "📈 Economic Health", "📝 Qualitative Analysis", "⚖️ Final Verdict"])

    with tab1:
        st.subheader("Executive Summary")
        st.markdown(parsed_data.get('executive_summary', "Not available."))
        st.divider()
        st.subheader("Key Vitals")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Market Cap", f"${parsed_data.get('market_cap', 0) / 1e9:.2f}B")
        col2.metric("Total Value Locked", f"${parsed_data.get('tvl', 0) / 1e9:.2f}B")
        col3.metric("Annualized Revenue", f"${parsed_data.get('revenue', 0) / 1e6:.2f}M")
        col4.metric("P/S Ratio", f"{parsed_data.get('ps_ratio', 0):.2f}")

    with tab2:
        st.subheader("Economic Health Analysis")
        chart_data = pd.DataFrame({
            "Metric": ["Market Cap", "Total Value Locked"],
            "Value (in Billions USD)": [parsed_data.get('market_cap', 0) / 1e9, parsed_data.get('tvl', 0) / 1e9]
        })
        st.bar_chart(chart_data.set_index("Metric"))
        st.markdown("### Capital & Trust (TVL)")
        st.markdown(parsed_data.get('tvl_analysis', "Not available."))
        st.markdown("### Financial Performance (Revenue)")
        st.markdown(parsed_data.get('financial_performance', "Not available."))

    with tab3:
        st.subheader("Protocol Overview & Security")
        st.markdown(parsed_data.get('overview', "Not available."))
        st.markdown(parsed_data.get('security', "Not available."))
        st.subheader("Tokenomics & On-Chain Health")
        st.markdown(parsed_data.get('supply_dynamics', "Not available."))
        st.markdown(parsed_data.get('holder_centralization', "Not available."))

    with tab4:
        st.subheader("Final Thesis")
        st.markdown("#### The Bull Case (Strengths) 👍")
        st.success(parsed_data.get('bull_case', "Not available."))
        st.markdown("#### The Bear Case (Risks) 👎")
        st.warning(parsed_data.get('bear_case', "Not available."))
        st.divider()
        st.markdown("### Concluding Recommendation 💡")
        st.info(parsed_data.get('conclusion', "Not available."))

else:
    st.info("Enter a project name in the sidebar to begin your analysis.")