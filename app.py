"""
CAP AI — Election Cybersecurity & Treasury Control Monitor
Main Streamlit application entry point.

Run with: streamlit run app.py
"""

from pathlib import Path

import streamlit as st

from utils.pages import (
    render_alerts,
    render_checklist,
    render_dashboard,
    render_excel_import,
    render_reports,
    render_risk_monitor,
    render_settings,
    render_treasury,
)
from utils.session_state import init_session_state
from utils.styling import get_logo_base64, inject_custom_css, render_footer, render_header

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="CAP AI — Election Cybersecurity & Treasury Control Monitor",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
LOGO_B64 = get_logo_base64(ASSETS_DIR)

# Initialize session and apply theme
init_session_state()
inject_custom_css(LOGO_B64)

# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
with st.sidebar:
    if LOGO_B64:
        st.markdown('<div class="sidebar-logo"></div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-name">CAP AI</div>
            <div class="sidebar-brand-sub">Security & Treasury Monitor</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    PAGES = {
        "Executive Dashboard": "📊",
        "Election Cybersecurity Checklist": "✅",
        "Cybersecurity Risk Monitor": "🔍",
        "Treasury & Banking Monitor": "🏦",
        "Excel Import Center": "📥",
        "Alerts & Findings": "🚨",
        "Reports": "📋",
        "Settings": "⚙️",
    }

    page_labels = [f"{icon}  {name}" for name, icon in PAGES.items()]
    page_map = {label: name for label, name in zip(page_labels, PAGES.keys())}

    selected_label = st.radio(
        "Navigation",
        page_labels,
        label_visibility="collapsed",
    )
    page = page_map[selected_label]

    st.markdown("---")
    st.caption("Demo mode — sample data loaded")
    if LOGO_B64 and (ASSETS_DIR / "cap-ai-logo(1).png").exists():
        st.image(str(ASSETS_DIR / "cap-ai-logo(1).png"), width=80)

# ---------------------------------------------------------------------------
# Main content area
# ---------------------------------------------------------------------------
render_header(LOGO_B64)

if page == "Executive Dashboard":
    render_dashboard(LOGO_B64)
elif page == "Election Cybersecurity Checklist":
    render_checklist()
elif page == "Cybersecurity Risk Monitor":
    render_risk_monitor()
elif page == "Treasury & Banking Monitor":
    render_treasury()
elif page == "Excel Import Center":
    render_excel_import()
elif page == "Alerts & Findings":
    render_alerts()
elif page == "Reports":
    render_reports()
elif page == "Settings":
    render_settings()

render_footer()
