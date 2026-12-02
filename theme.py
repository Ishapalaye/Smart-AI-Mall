import streamlit as st

GREEN = "#0c831f"
GREEN_DARK = "#096316"
INK = "#1f2430"
MUTED = "#6b7280"

CSS = f"""
<style>
.stApp {{ background: #f6f7f9; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1280px; }}
h1, h2, h3 {{ color: {INK}; }}
#MainMenu, footer {{ visibility: hidden; }}
.stDeployButton, [data-testid="stDeployButton"] {{ display: none; }}

/* sidebar */
[data-testid="stSidebar"] {{ background: #ffffff; border-right: 1px solid #e8eaee; }}
[data-testid="stSidebarNav"] a {{ border-radius: 10px; margin: 2px 8px; }}
[data-testid="stSidebarNav"] a[aria-current="page"] {{
    background: #e8f5e9; color: {GREEN_DARK}; font-weight: 600; }}

/* green banner */
.hero {{
    background: linear-gradient(120deg, {GREEN} 0%, #19a331 60%, #5cc46a 100%);
    border-radius: 20px; padding: 26px 30px; margin-bottom: 22px; color: #fff;
    display: flex; align-items: center; gap: 18px;
    box-shadow: 0 10px 28px rgba(12,131,31,.22); position: relative; overflow: hidden; }}
.hero::after {{ content: ""; position: absolute; right: -40px; top: -60px; width: 230px; height: 230px;
    border-radius: 50%; background: rgba(248,203,70,.35); }}
.hero-icon {{ font-size: 42px; background: rgba(255,255,255,.18); border-radius: 16px;
    width: 70px; height: 70px; display: flex; align-items: center; justify-content: center; z-index: 1; }}
.hero h1 {{ color: #fff !important; margin: 0; font-size: 30px; font-weight: 800; padding: 0; }}
.hero p {{ margin: 4px 0 0; opacity: .92; font-size: 15px; }}
.hero-text {{ z-index: 1; }}

/* number cards (st.metric) */
[data-testid="stMetric"] {{
    background: #fff; border: 1px solid #eceef2; border-radius: 16px; padding: 16px 18px;
    box-shadow: 0 2px 10px rgba(20,30,50,.05); }}
[data-testid="stMetricLabel"] {{ color: {MUTED}; font-weight: 600; }}
[data-testid="stMetricValue"] {{ color: {INK}; font-weight: 800; }}

/* buttons and inputs */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {{
    border-radius: 12px; font-weight: 700; border: 1px solid #d9dde3; padding: .55rem 1.1rem; }}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
    background: {GREEN}; border-color: {GREEN}; color: #fff; }}
.stButton > button[kind="primary"]:hover {{ background: {GREEN_DARK}; border-color: {GREEN_DARK}; }}
.stTextInput input, .stNumberInput input, [data-baseweb="select"] > div {{ border-radius: 12px; }}

/* tabs, tables, alerts */
.stTabs [data-baseweb="tab"] {{ border-radius: 10px 10px 0 0; padding: 8px 16px; font-weight: 600; }}
.stTabs [aria-selected="true"] {{ color: {GREEN_DARK}; }}
[data-testid="stDataFrame"] {{ border: 1px solid #eceef2; border-radius: 14px; overflow: hidden; }}
[data-testid="stAlert"] {{ border-radius: 14px; }}
</style>
"""


def apply_theme():
    """Call once at the top of every page."""
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(icon, title, subtitle=""):
    """Big green banner used as the page title."""
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    html = (f'<div class="hero"><div class="hero-icon">{icon}</div>'
            f'<div class="hero-text"><h1>{title}</h1>{sub}</div></div>')
    st.markdown(html, unsafe_allow_html=True)