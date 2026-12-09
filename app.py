"""DataDoctor - AI-Powered Data Analytics Studio. Run: streamlit run app.py"""
import streamlit as st
from config import APP_NAME, APP_TAGLINE, VERSION, THEMES
from utils.state import init_state
from modules import (dashboard, data_upload, data_quality, data_cleaning, eda, visualization, sql_lab, ai_assistant,
                     business_intelligence, report_generator, transformation, project_manager, settings)

st.set_page_config(page_title=f"{APP_NAME} - {APP_TAGLINE}", page_icon="🩺", layout="wide", initial_sidebar_state="expanded")
init_state()

PAGES = {
    "Dashboard": ("🏠", dashboard), "Data Upload": ("📤", data_upload), "Data Quality": ("🩺", data_quality),
    "Data Cleaning": ("🧹", data_cleaning), "EDA": ("🔍", eda), "Visualization Studio": ("📊", visualization),
    "SQL Query Lab": ("🧮", sql_lab), "AI Assistant": ("🤖", ai_assistant), "Business Intelligence": ("💼", business_intelligence),
    "Transformation": ("🔧", transformation), "Report Generator": ("📄", report_generator),
    "Project Workspace": ("🗂️", project_manager), "Settings": ("⚙️", settings),
}


def inject_css():
    t = THEMES[st.session_state.theme]
    st.markdown(f"""<style>
    .stApp {{ background:{t['bg']}; color:{t['text']}; }}
    .stApp, .stApp p, .stApp label, .stApp span, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{ color:{t['text']}; }}
    [data-testid=stSidebar] {{ background:{t['side']}; }}
    [data-testid=stSidebar] * {{ color:#E6EBF2 !important; }}
    header[data-testid=stHeader] {{ background:transparent; }}
    .block-container {{ padding-top:2rem; max-width:1300px; }}
    .brand {{ font-size:1.5rem; font-weight:800; letter-spacing:-.5px; }} .brand span {{ color:{t['accent']}; }}
    .tag {{ font-size:.75rem; opacity:.7; margin-bottom:1rem; }}
    .ph {{ font-weight:800; letter-spacing:-.5px; margin-bottom:0; }} .ps {{ color:{t['muted']} !important; margin-top:.2rem; margin-bottom:1.2rem; }}
    .kpi {{ background:{t['card']}; border:1px solid {t['border']}; border-radius:14px; padding:1rem 1.2rem; box-shadow:0 1px 3px rgba(0,0,0,.06); }}
    .kl {{ font-size:.75rem; text-transform:uppercase; letter-spacing:.06em; color:{t['muted']}; }}
    .kv {{ font-size:1.7rem; font-weight:800; color:{t['accent']}; line-height:1.3; }} .ks {{ font-size:.75rem; color:{t['muted']}; }}
    .empty {{ text-align:center; padding:3rem 1rem; border:2px dashed {t['border']}; border-radius:16px; background:{t['card']}; margin-bottom:1rem; }}
    .card {{ background:{t['card']}; border:1px solid {t['border']}; border-radius:14px; padding:1rem 1.2rem; margin-bottom:.8rem; }}
    .good {{ color:#16A34A !important; }} .warn {{ color:#D97706 !important; }} .bad {{ color:#DC2626 !important; }}
    div[data-testid=stDataFrame] {{ border:1px solid {t['border']}; border-radius:10px; }}
    .stButton>button, .stDownloadButton>button {{ border-radius:10px; font-weight:600; }}
    #MainMenu, footer {{ visibility:hidden; }}
    </style>""", unsafe_allow_html=True)


inject_css()
with st.sidebar:
    st.markdown(f"<div class='brand'>🩺 Data<span>Doctor</span></div><div class='tag'>{APP_TAGLINE} · v{VERSION}</div>", unsafe_allow_html=True)
    page = st.radio("Navigation", list(PAGES), format_func=lambda p: f"{PAGES[p][0]}  {p}", key="nav", label_visibility="collapsed")
    n = len(st.session_state.datasets)
    st.markdown(f"---\n<div class='tag'>{n} dataset(s) in memory · all processing is local</div>", unsafe_allow_html=True)

try:
    PAGES[page][1].render()
except Exception as exc:  # never show a raw stack trace to the user
    st.error(f"Something went wrong on this page: {exc}")
    with st.expander("Technical details"):
        st.exception(exc)
