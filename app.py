import streamlit as st
import re
import pandas as pd
import altair as alt
from main import create_due_diligence_agent
from langchain.callbacks.base import BaseCallbackHandler
from typing import Any

# --- Page Configuration (Must be the first Streamlit command) ---
st.set_page_config(
    page_title="ChainSleuth AI Analyst",
    page_icon="🕵️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS (Minimal, for specific component tweaks) ---
st.markdown("""
<style>
    /* Fix for metric text color in dark theme */
    .stMetric label, .stMetric [data-testid="stMetricValue"] {
        color: var(--text-color) !important;
    }
    /* Style for expander header */
    .st-expander-header {
        font-size: 1.1em;
        font-weight: bold;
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
        self.log_text += f"🧠 **Thinking:** I need to use the `{action.tool}` tool with input: `{action.tool_input}`\n\n"
        self.container.markdown(self.log_text)
    def on_tool_end(self, output: str, **kwargs: Any) -> Any:
        self.log_text += f"✅ **Observation:** The tool returned:\n\n```\n{output}\n```\n\n---\n\n"
        self.container.markdown(self.log_text)


# --- FINAL, ROBUST PARSING FUNCTION (Synced with main.py prompt) ---
def parse_final_report(report_text):
    data = {}
    patterns = {
        'project_name': r"\*\*Project Memorandum: (.*?)\s\(",
        'macro_env': r"\*\*Section 1: Macroeconomic Environment\*\*\s*\n(.*?)(?=\n\n\*\*Section 2:|$)",
        'executive_summary': r"\*\*Section 2: Executive Summary\*\*\s*\n(.*?)(?=\n\n\*\*Section 3:|$)",
        'overview_security': r"\*\*Section 3: Protocol Overview and Security Assessment\*\*\s*\n(.*?)(?=\n\n\*\*Section 4:|$)",
        'tokenomics_onchain': r"\*\*Section 4: On-Chain and Tokenomic Forensics\*\*\s*\n(.*?)(?=\n\n\*\*Section 5:|$)",
        'economic_health': r"\*\*Section 5: Economic Health and Valuation Analysis\*\*\s*\n(.*?)(?=\n\n\*\*Section 6:|$)",
        'social_sentiment': r"\*\*Section 6: Narrative & Social Sentiment\*\*\s*\n(.*?)(?=\n\n\*\*Section 7:|$)",
        'final_thesis': r"\*\*Section 7: Final Thesis\*\*\s*\n(.*?)$"
    }

    for key, pattern in patterns.items():
        match = re.search(pattern, report_text, re.DOTALL | re.IGNORECASE)
        data[key] = match.group(1).strip() if match else f"Could not parse {key}."

    try:
        data['market_cap'] = float(re.search(r"Market Cap:\s*\$([\d,]+\.\d+)", report_text, re.IGNORECASE).group(1).replace(',', ''))
        data['tvl'] = float(re.search(r"Total Value Locked \(TVL\):\s*\$([\d,]+\.\d+)", report_text, re.IGNORECASE).group(1).replace(',', ''))
        data['revenue'] = float(re.search(r"Annualized Revenue(?: \(Estimate\))?:\s*\$([\d,]+\.\d+)", report_text, re.IGNORECASE).group(1).replace(',', ''))
    except (AttributeError, ValueError):
        data['market_cap'], data['tvl'], data['revenue'] = 0, 0, 0
    return data


# --- Agent Initialization ---
@st.cache_resource
def get_agent():
    return create_due_diligence_agent()
agent_executor = get_agent()

# --- Initialize Session State ---
if 'history' not in st.session_state:
    st.session_state.history = []
if 'current_report' not in st.session_state:
    st.session_state.current_report = None

# --- Sidebar UI ---
with st.sidebar:
    st.image("https://storage.googleapis.com/gemini-codelab-images/ChainSleuth_logo_dark.png", width=250)
    st.markdown("# ChainSleuth AI Analyst")
    project_name = st.text_input("Enter Project Name", key="project_input", placeholder="e.g., Aave, Pendle")
    run_button = st.button("Run New Analysis", type="primary", use_container_width=True)
    st.divider()
    st.markdown("### 📜 Analysis History")
    if st.session_state.history:
        history_options = [f"{i+1}. {item['project_name']}" for i, item in enumerate(st.session_state.history)]
        selected_report_str = st.sidebar.selectbox("View a previous report:", options=history_options, index=None, placeholder="Select a report")
        if selected_report_str:
            selected_index = int(selected_report_str.split('.')[0]) - 1
            st.session_state.current_report = st.session_state.history[selected_index]

# --- Main Page Logic ---
if run_button and project_name:
    st.session_state.current_report = None
    log_container = st.expander("🕵️ ChainSleuth's Live Thought Process...", expanded=True)
    log_placeholder = log_container.empty()
    log_handler = StreamlitLogHandler(log_placeholder)
    query = f"Perform a full, final due diligence report on the project: {project_name}"
    result = agent_executor.invoke({"input": query}, config={'callbacks': [log_handler]})
    new_report = {'project_name': project_name, 'report_text': result['output']}
    st.session_state.history.insert(0, new_report)
    st.session_state.current_report = new_report
    st.rerun()

# --- Display Report ---
if st.session_state.current_report:
    parsed_data = parse_final_report(st.session_state.current_report['report_text'])
    st.title(f"Memorandum: {st.session_state.current_report['project_name']}")

    # --- Create a Dashboard Layout ---
    col1, col2 = st.columns([1, 1.2]) # Create two columns

    with col1:
        st.subheader("Key Vitals")
        mcap = parsed_data.get('market_cap', 0)
        tvl = parsed_data.get('tvl', 0)
        rev = parsed_data.get('revenue', 0)
        
        st.metric("Market Cap", f"${mcap/1e9:.2f}B" if mcap > 1e9 else f"${mcap/1e6:.2f}M")
        st.metric("Total Value Locked", f"${tvl/1e9:.2f}B" if tvl > 1e9 else f"${tvl/1e6:.2f}M")
        st.metric("Annualized Revenue", f"${rev/1e9:.2f}B" if rev > 1e9 else f"${rev/1e6:.2f}M")
        
        st.subheader("Valuation Ratios")
        st.metric("MCap / TVL Ratio", f"{mcap/tvl:.2f}" if tvl > 0 else "N/A")
        st.metric("Price-to-Sales Ratio", f"{mcap/rev:.2f}" if rev > 0 else "N/A")

        st.subheader("Economic Health")
        chart_df = pd.DataFrame({
            "Metric": ["Market Cap", "TVL", "Revenue"],
            "USD (in Millions)": [mcap/1e6, tvl/1e6, rev/1e6]
        })
        chart = alt.Chart(chart_df).mark_bar(cornerRadius=5).encode(
            x=alt.X('Metric:N', sort=None, title=None),
            y=alt.Y('USD (in Millions):Q', title="Value (in Millions USD)"),
            color=alt.Color('Metric:N', scale=alt.Scale(range=['#5ac8fa', '#7b61ff', '#16c784']), legend=None)
        ).properties(height=250)
        st.altair_chart(chart, use_container_width=True)

    with col2:
        tab_summary, tab_qual, tab_quant, tab_social, tab_thesis = st.tabs(["💡 Summary", "📝 Overview", "🔗 On-Chain", "💬 Socials", "⚖️ Thesis"])

        with tab_summary:
            st.subheader("Executive Summary")
            st.markdown(parsed_data.get('executive_summary'))
        
        with tab_qual:
            st.subheader("Protocol Overview & Security")
            st.markdown(parsed_data.get('overview_security'))
            
        with tab_quant:
            st.subheader("On-Chain & Tokenomics")
            st.markdown(parsed_data.get('tokenomics_onchain'))
        
        with tab_social:
            st.subheader("Narrative & Social Sentiment")
            st.markdown(parsed_data.get('social_sentiment'))

        with tab_thesis:
            st.subheader("Final Thesis")
            st.markdown(parsed_data.get('final_thesis'))

else:
    st.info("Enter a project name in the sidebar to begin your analysis.")
