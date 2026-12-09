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
    [data-testid=stSidebar], [data-testid=stSidebar] > div, [data-testid=stSidebarContent] {{ background:linear-gradient(185deg,#0B1020 0%,#0F172A 60%,#111B33 100%) !important; }}
    [data-testid=stSidebar] {{ border-right:1px solid rgba(255,255,255,.07); box-shadow:4px 0 24px rgba(0,0,0,.18); }}
    .dd-brand {{ display:flex; align-items:center; gap:12px; padding:4px 8px 18px; }}
    .dd-logo {{ width:40px; height:40px; border-radius:12px; display:flex; align-items:center; justify-content:center; font-size:1.3rem;
               background:linear-gradient(135deg,{t['accent']},#22D3EE); box-shadow:0 6px 18px {t['accent']}66; }}
    .dd-name {{ font-size:1.25rem; font-weight:800; letter-spacing:-.4px; line-height:1.1; }}
    .dd-name span {{ background:linear-gradient(90deg,{t['accent']},#22D3EE); -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }}
    .dd-sub {{ font-size:.68rem; opacity:.55; letter-spacing:.02em; margin-top:2px; }}
    .dd-sec {{ font-size:.66rem; letter-spacing:.16em; text-transform:uppercase; opacity:.4; padding:6px 12px 6px; }}
    [data-testid=stSidebar] [role=radiogroup] {{ gap:3px; }}
    [data-testid=stSidebar] [data-baseweb=radio] {{ padding:10px 14px; border-radius:12px; width:100%; margin:0; transition:all .18s ease; cursor:pointer; }}
    [data-testid=stSidebar] [data-baseweb=radio] > div:first-child {{ display:none !important; }}
    [data-testid=stSidebar] [data-baseweb=radio]:hover {{ background:rgba(255,255,255,.06); transform:translateX(2px); }}
    [data-testid=stSidebar] [data-baseweb=radio]:has(input:checked) {{ background:linear-gradient(90deg,{t['accent']}47,{t['accent']}0F);
        box-shadow:inset 0 0 0 1px {t['accent']}59, 0 4px 14px {t['accent']}26; }}
    [data-testid=stSidebar] [data-baseweb=radio]:has(input:checked) p {{ font-weight:700; color:#fff !important; }}
    [data-testid=stSidebar] [data-baseweb=radio] p {{ font-size:.92rem; letter-spacing:.005em; opacity:.82; }}
    [data-testid=stSidebar] [data-baseweb=radio]:has(input:checked) p {{ opacity:1; }}
    .dd-status {{ margin-top:1.2rem; padding:12px 14px; border-radius:14px; background:rgba(255,255,255,.05); border:1px solid rgba(255,255,255,.08); font-size:.78rem; }}
    .dd-status b {{ font-size:.85rem; }} .dd-dot {{ display:inline-block; width:8px; height:8px; border-radius:50%; background:#34D399; margin-right:7px; box-shadow:0 0 8px #34D399; }}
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
    st.markdown(f"<div class='dd-brand'><div class='dd-logo'>🩺</div><div><div class='dd-name'>Data<span>Doctor</span></div>"
                f"<div class='dd-sub'>{APP_TAGLINE} · v{VERSION}</div></div></div><div class='dd-sec'>Workspace</div>", unsafe_allow_html=True)
    page = st.radio("Navigation", list(PAGES), format_func=lambda p: f"{PAGES[p][0]}  {p}", key="nav", label_visibility="collapsed")
    n = len(st.session_state.datasets)
    st.markdown(f"<div class='dd-status'><span class='dd-dot'></span><b>Local processing</b><br>{n} dataset{'s' if n != 1 else ''} in memory<br>"
                f"<span style='opacity:.55'>Your data never leaves this session</span></div>", unsafe_allow_html=True)

try:
    PAGES[page][1].render()
except Exception as exc:  # never show a raw stack trace to the user
    st.error(f"Something went wrong on this page: {exc}")
    with st.expander("Technical details"):
        st.exception(exc)
