"""Custom CSS and UI styling for CAP AI Monitor."""

import base64
from pathlib import Path


def get_logo_base64(assets_dir: Path) -> str | None:
    """Encode logo image as base64 for inline CSS/HTML."""
    logo_path = assets_dir / "cap-ai-logo(1).png"
    if not logo_path.exists():
        for candidate in assets_dir.glob("cap-ai-logo*"):
            logo_path = candidate
            break
    if logo_path.exists():
        with open(logo_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return None


def inject_custom_css(logo_b64: str | None = None) -> None:
    """Inject premium dark cybersecurity theme CSS."""
    import streamlit as st

    logo_css = ""
    if logo_b64:
        logo_css = f"""
        .sidebar-logo {{
            background-image: url('data:image/png;base64,{logo_b64}');
            background-size: contain;
            background-repeat: no-repeat;
            background-position: center;
            width: 120px;
            height: 120px;
            margin: 0 auto 0.5rem auto;
        }}
        .header-logo {{
            background-image: url('data:image/png;base64,{logo_b64}');
            background-size: contain;
            background-repeat: no-repeat;
            width: 64px;
            height: 64px;
            flex-shrink: 0;
        }}
        """

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', sans-serif;
        }}

        .stApp {{
            background: linear-gradient(135deg, #0a1628 0%, #0d2137 40%, #0a1628 100%);
        }}

        [data-testid="stSidebar"] {{
            background: linear-gradient(180deg, #0d2137 0%, #0a1628 100%);
            border-right: 1px solid rgba(0, 212, 255, 0.15);
        }}

        [data-testid="stSidebar"] .stRadio label {{
            color: #e2e8f0 !important;
            font-weight: 500;
        }}

        .main-header {{
            background: rgba(13, 33, 55, 0.75);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(0, 212, 255, 0.2);
            border-radius: 16px;
            padding: 1.25rem 1.75rem;
            margin-bottom: 1.5rem;
            display: flex;
            align-items: center;
            gap: 1.25rem;
        }}

        .main-header h1 {{
            color: #00d4ff;
            font-size: 1.75rem;
            font-weight: 700;
            margin: 0;
            line-height: 1.2;
        }}

        .main-header .subtitle {{
            color: #94a3b8;
            font-size: 0.95rem;
            margin: 0.25rem 0 0 0;
        }}

        .cisa-badge {{
            display: inline-block;
            background: rgba(0, 212, 255, 0.15);
            color: #00d4ff;
            border: 1px solid rgba(0, 212, 255, 0.4);
            border-radius: 20px;
            padding: 0.25rem 0.85rem;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.03em;
            margin-top: 0.5rem;
        }}

        .glass-card {{
            background: rgba(13, 33, 55, 0.65);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(0, 212, 255, 0.18);
            border-radius: 14px;
            padding: 1.25rem;
            margin-bottom: 1rem;
            transition: border-color 0.2s ease;
        }}

        .glass-card:hover {{
            border-color: rgba(0, 212, 255, 0.35);
        }}

        .kpi-card {{
            background: rgba(13, 33, 55, 0.7);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(0, 212, 255, 0.2);
            border-radius: 14px;
            padding: 1.1rem 1.25rem;
            text-align: center;
            min-height: 110px;
        }}

        .kpi-label {{
            color: #94a3b8;
            font-size: 0.78rem;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 0.4rem;
        }}

        .kpi-value {{
            font-size: 1.85rem;
            font-weight: 700;
            line-height: 1.1;
        }}

        .kpi-green {{ color: #22c55e; }}
        .kpi-yellow {{ color: #eab308; }}
        .kpi-red {{ color: #ef4444; }}
        .kpi-blue {{ color: #00d4ff; }}

        .priority-card {{
            background: rgba(13, 33, 55, 0.6);
            border-left: 4px solid #00d4ff;
            border-radius: 0 12px 12px 0;
            padding: 0.9rem 1.1rem;
            margin-bottom: 0.75rem;
            color: #e2e8f0;
            font-size: 0.92rem;
        }}

        .priority-card.critical {{ border-left-color: #ef4444; }}
        .priority-card.warning {{ border-left-color: #eab308; }}

        .app-footer {{
            text-align: center;
            color: #64748b;
            font-size: 0.8rem;
            padding: 1.5rem 0 0.5rem 0;
            border-top: 1px solid rgba(0, 212, 255, 0.1);
            margin-top: 2rem;
        }}

        .sidebar-brand {{
            text-align: center;
            padding: 0.5rem 0 1rem 0;
            border-bottom: 1px solid rgba(0, 212, 255, 0.15);
            margin-bottom: 1rem;
        }}

        .sidebar-brand-name {{
            color: #00d4ff;
            font-weight: 700;
            font-size: 1.1rem;
            margin-top: 0.5rem;
        }}

        .sidebar-brand-sub {{
            color: #64748b;
            font-size: 0.72rem;
        }}

        {logo_css}

        div[data-testid="stMetric"] {{
            background: rgba(13, 33, 55, 0.65);
            border: 1px solid rgba(0, 212, 255, 0.15);
            border-radius: 12px;
            padding: 0.75rem;
        }}

        div[data-testid="stMetric"] label {{
            color: #94a3b8 !important;
        }}

        div[data-testid="stMetric"] [data-testid="stMetricValue"] {{
            color: #00d4ff !important;
        }}

        .stDataFrame {{
            border-radius: 12px;
            overflow: hidden;
        }}

        h1, h2, h3 {{
            color: #e2e8f0 !important;
        }}

        .stTabs [data-baseweb="tab"] {{
            color: #94a3b8;
        }}

        .stTabs [aria-selected="true"] {{
            color: #00d4ff !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(logo_b64: str | None = None) -> None:
    """Render top application header with logo and badge."""
    import streamlit as st

    logo_div = '<div class="header-logo"></div>' if logo_b64 else ""
    st.markdown(
        f"""
        <div class="main-header">
            {logo_div}
            <div>
                <h1>CAP AI</h1>
                <p class="subtitle">Election Cybersecurity &amp; Treasury Control Monitor</p>
                <span class="cisa-badge">CISA-Aligned Monitoring</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    """Render application footer."""
    import streamlit as st

    st.markdown(
        """
        <div class="app-footer">
            CAP AI | Security posture monitoring and financial control analytics
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, color_class: str = "kpi-blue") -> str:
    """Return HTML for a KPI card."""
    return f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value {color_class}">{value}</div>
    </div>
    """

def severity_color(severity: str) -> str:
    """Map severity string to color class."""
    mapping = {
        "Low": "kpi-green",
        "Medium": "kpi-yellow",
        "High": "kpi-red",
        "Critical": "kpi-red",
        "Compliant": "kpi-green",
        "In Progress": "kpi-yellow",
        "Not Started": "kpi-red",
        "Needs Review": "kpi-yellow",
        "Not Applicable": "kpi-blue",
    }
    return mapping.get(severity, "kpi-blue")
