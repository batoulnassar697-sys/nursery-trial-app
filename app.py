import os
import pathlib
import tempfile
from pathlib import Path as _P
try:
    MEDIA_DIR = _P(__file__).resolve().parent / "media"
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    MEDIA_DIR = _P(tempfile.gettempdir()) / "nursery_media"
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
import io, json
from pathlib import Path
from contextlib import redirect_stdout
import streamlit as st
import streamlit.components.v1 as _st_components
from dev_lock import enforce_app_lock_or_stop

import sys as _sys
if "models" in _sys.modules and getattr(_sys.modules["models"], "__spec__", None) is None:
    _sys.modules.pop("models", None)
try:
    from models import Activitylog, Bookletlog, Circletimelog, Meallog, Monthlyhighlightslog, Dailyreport, ChildRegistry
except KeyError:
    import importlib.util as _ilu, sys as _sys
    _m_path = _P(__file__).resolve().parent / "models.py"
    _spec = _ilu.spec_from_file_location("models", str(_m_path))
    _mod = _ilu.module_from_spec(_spec)
    _sys.modules["models"] = _mod
    _spec.loader.exec_module(_mod)
    Activitylog = _mod.Activitylog
    Bookletlog = _mod.Bookletlog
    Circletimelog = _mod.Circletimelog
    Meallog = _mod.Meallog
    Monthlyhighlightslog = _mod.Monthlyhighlightslog
    Dailyreport = _mod.Dailyreport
    ChildRegistry = _mod.ChildRegistry

PARENT_FOOD_NOTE = "Note: No sweets or fruits are served during breakfast; they are served in snacks after lunch."

def _bi(ar_text: str, en_text: str) -> str:
    return ar_text if st.session_state.get("ui_lang", "العربية") == "العربية" else en_text

def _is_ar_now() -> bool:
    return st.session_state.get("ui_lang", "العربية") == "العربية"

st.set_page_config(page_title="Miss Mamy British Academy | Nursery App", page_icon="🏫", layout="wide")

# === MISS_MAMY_OUTER_THEME_START ===
def _mm_apply_outer_theme():
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(180deg, #F7FAFC 0%, #FDF8FA 55%, #F4F7FB 100%);
        }
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 3rem;
            max-width: 1180px;
        }
        [data-testid="stSidebar"] {
            background: #FFFFFF;
            border-right: 1px solid #E6ECF2;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: #FFFFFF;
            border-radius: 18px;
            border: 1px solid #E5ECF3;
            box-shadow: 0 8px 24px rgba(29, 79, 124, 0.06);
            padding: 0.35rem 0.5rem;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #1D4F7C 0%, #2B6CB0 100%);
            border: none;
            border-radius: 12px;
            font-weight: 700;
            box-shadow: 0 6px 16px rgba(29, 79, 124, 0.18);
        }
        .stButton > button:hover {
            transform: translateY(-1px);
        }
        .mm-hero-banner {
            background: linear-gradient(120deg, #1D4F7C 0%, #2B6CB0 62%, #EA5B9B 140%);
            color: #FFFFFF;
            padding: 1.35rem 1.6rem;
            border-radius: 22px;
            margin-bottom: 1.1rem;
            box-shadow: 0 12px 28px rgba(29, 79, 124, 0.16);
        }
        .mm-hero-banner h1, .mm-hero-banner p {
            color: #FFFFFF !important;
            margin: 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
# === MISS_MAMY_OUTER_THEME_END ===

_mm_apply_outer_theme()

st.markdown(
    """
    <style>
        :root {
            color-scheme: light !important;
        }
        [data-testid="stForm"],
        [data-testid="stExpander"],
        [data-testid="stVerticalBlockBorderWrapper"],
        .stAlert,
        [data-baseweb="input"],
        [data-baseweb="textarea"],
        [data-baseweb="select"] > div {
            background-color: rgba(255, 255, 255, 0.94) !important;
            color: #111827 !important;
        }
        .stApp input,
        .stApp textarea,
        .stApp select {
            background-color: #ffffff !important;
            color: #111827 !important;
            -webkit-text-fill-color: #111827 !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    """
    <style>
        header[data-testid="stHeader"],
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        [class*="viewerBadge"],
        [class*="stActionButton"],
        a[href*="github.com"],
        a[title*="GitHub" i],
        button[title*="GitHub" i] {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
            pointer-events: none !important;
            width: 0 !important;
            height: 0 !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# === MISS_MAMY_LOGIN_SKIN_START ===
st.markdown(
    """
    <style>
        /* Match login / lock card with the rest of Miss Mamy British Academy */
        [data-testid="stForm"] {
            background: rgba(255, 255, 255, 0.96) !important;
            border: 1px solid #dce6f0 !important;
            border-radius: 22px !important;
            padding: 1.5rem 1.6rem !important;
            box-shadow: 0 14px 34px rgba(23, 63, 99, 0.10) !important;
        }
        [data-testid="stForm"] input,
        [data-testid="stForm"] [data-baseweb="input"] > div {
            border-radius: 12px !important;
            border-color: #d5e0ec !important;
        }
        [data-testid="stForm"] button[kind="primary"],
        [data-testid="stForm"] button[type="submit"] {
            background: linear-gradient(135deg, #1d4f7c 0%, #2b6cb0 65%, #c9568b 165%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 12px !important;
            font-weight: 700 !important;
            padding: 0.6rem 1.2rem !important;
            box-shadow: 0 8px 20px rgba(29, 79, 124, 0.18) !important;
        }
        .mm-login-brand {
            background: linear-gradient(125deg, #173f63 0%, #1d4f7c 58%, #c9568b 150%);
            color: #ffffff !important;
            border-radius: 20px;
            padding: 1.15rem 1.4rem;
            margin-bottom: 1rem;
            box-shadow: 0 12px 26px rgba(23, 63, 99, 0.16);
        }
        .mm-login-brand h2, .mm-login-brand p {
            color: #ffffff !important;
            margin: 0;
        }
    </style>
    """,
    unsafe_allow_html=True,
)
# === MISS_MAMY_LOGIN_SKIN_END ===

enforce_app_lock_or_stop()
st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #f8fafc 0%, #eef6ff 55%, #fff9f2 100%);
        }
        [data-testid="stForm"], [data-testid="stExpander"], .stAlert {
            background-color: rgba(255, 255, 255, 0.88);
            border-radius: 12px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# === MISS_MAMY_OUTER_SKIN_START ===
st.markdown(
    """
    <style>
        .stApp {
            background: radial-gradient(circle at top right, #fff4f8 0%, #f4f8fc 45%, #eef4fa 100%);
            color: #111827;
        }
        .block-container {
            max-width: 1220px;
            padding-top: 1.3rem;
            padding-bottom: 3rem;
        }
        [data-testid="stSidebar"] {
            background: rgba(255, 255, 255, 0.94);
            border-right: 1px solid #dce6f0;
        }
        [data-testid="stForm"],
        [data-testid="stExpander"],
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(255, 255, 255, 0.96);
            border-radius: 18px;
            border: 1px solid #e2eaf2;
            box-shadow: 0 10px 26px rgba(29, 79, 124, 0.06);
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #1d4f7c 0%, #2b6cb0 65%, #d95f98 160%);
            color: #ffffff !important;
            border: none;
            border-radius: 12px;
            font-weight: 700;
            padding: 0.55rem 1.1rem;
            box-shadow: 0 8px 18px rgba(29, 79, 124, 0.18);
        }
        .stButton > button {
            border-radius: 12px;
            border: 1px solid #d5e0ec;
            font-weight: 600;
        }
        .mm-outer-hero { display: none !important;
            background: linear-gradient(125deg, #173f63 0%, #1d4f7c 55%, #c9568b 145%);
            color: #ffffff;
            border-radius: 22px;
            padding: 1.35rem 1.65rem;
            margin: 0.35rem 0 1.15rem 0;
            box-shadow: 0 14px 30px rgba(23, 63, 99, 0.18);
            border: 1px solid rgba(255, 255, 255, 0.18);
        }
        .mm-outer-hero h1, .mm-outer-hero p, .mm-outer-hero span {
            color: #ffffff !important;
            margin: 0;
        }
    </style>
    """,
    unsafe_allow_html=True,
)
# === MISS_MAMY_OUTER_SKIN_END ===

# === MISS_MAMY_HERO_BANNER_START ===
def _mm_is_ar_ui() -> bool:
    for k in ("ui_lang", "lang", "app_lang", "selected_lang"):
        v = st.session_state.get(k)
        if isinstance(v, str) and v.strip():
            vl = v.strip().lower()
            if vl in ("العربية", "ar", "arabic", "عربي"):
                return True
            if vl in ("english", "en", "إنجليزي", "الانجليزية"):
                return False
    if "_is_ar_now" in globals():
        try:
            return bool(_is_ar_now())
        except Exception:
            pass
    return True

def _mm_render_outer_hero():
    return None
# === MISS_MAMY_HERO_BANNER_END ===


# === Miss Mamy British Academy Branding ===
import base64 as _mm_b64
from pathlib import Path as _MmPath

_mm_dir = _MmPath(__file__).resolve().parent
_mm_bg_file = _mm_dir / "bg.jpg"
_mm_logo_file = _mm_dir / "logo.jpg"

if _mm_bg_file.exists():
    _mm_bg_encoded = _mm_b64.b64encode(_mm_bg_file.read_bytes()).decode("utf-8")
    st.markdown(
        f"""
        <style>
            .stApp {{
                background-image: url("data:image/jpeg;base64,{_mm_bg_encoded}");
                background-size: cover;
                background-position: center top;
                background-attachment: fixed;
                background-repeat: no-repeat;
            }}
            [data-testid="stForm"], [data-testid="stExpander"], .stAlert {{
                background-color: rgba(255, 255, 255, 0.90) !important;
                border-radius: 14px !important;
            }}
            [data-testid="stSidebar"] {{
                background-color: rgba(255, 255, 255, 0.92) !important;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )

if _mm_logo_file.exists():
    _mm_logo_encoded = _mm_b64.b64encode(_mm_logo_file.read_bytes()).decode("utf-8")
    st.markdown(
        f"""
        <div class="mm-logo-wrap">
            <img src="data:image/jpeg;base64,{_mm_logo_encoded}" alt="Miss Mamy British Academy" style="max-width: 340px; width: 85%; border-radius: 14px; box-shadow: 0 4px 14px rgba(0,0,0,0.08);" />
        </div>
        """,
        unsafe_allow_html=True,
    )


st.markdown(
    """
    <style>
        .stApp, .stApp p, .stApp span, .stApp label, .stApp li,
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
        [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"],
        [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label {
            color: #111827 !important;
        }
        .stApp input, .stApp textarea, .stApp select {
            color: #111827 !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    """
    <style>
        .stApp hr, [data-testid="stMarkdownContainer"] hr {
            display: none !important;
            border: none !important;
        }
        [data-testid="stMarkdownContainer"] {
            border: none !important;
            box-shadow: none !important;
            background: transparent !important;
        }
        [data-testid="stForm"], [data-testid="stExpander"] {
            border: none !important;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04) !important;
        }
        @media (max-width: 768px) {
            .stApp, .stApp p, .stApp span, .stApp label, .stApp li,
            .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
            [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"] {
                color: #111827 !important;
                border-bottom: none !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    """
    <style>
        /* منع تكسير الكلمات حرف بحرف في أي مكان */
        .stApp, .stApp p, .stApp span, .stApp div, .stApp label {
            word-break: normal !important;
            overflow-wrap: break-word !important;
        }
        /* ضبط لون الخط الأسود الواضح */
        .stApp, .stApp p, .stApp span, .stApp label, .stApp li,
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
        [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"] {
            color: #111827 !important;
        }
        /* إخفاء الخطوط الفاصلة العشوائية */
        .stApp hr, [data-testid="stMarkdownContainer"] hr {
            display: none !important;
        }
        /* ضبط المقاسات على شاشة الموبايل */
        @media (max-width: 768px) {
            [data-testid="stSidebar"][aria-expanded="false"] {
                display: none !important;
                width: 0px !important;
                min-width: 0px !important;
            }
            [data-testid="stSidebar"][aria-expanded="true"] {
                width: 80vw !important;
                max-width: 300px !important;
            }
            h1, .stApp h1 {
                font-size: 1.55rem !important;
                line-height: 1.35 !important;
            }
            h2, .stApp h2 {
                font-size: 1.25rem !important;
                line-height: 1.35 !important;
            }
            h3, .stApp h3 {
                font-size: 1.08rem !important;
                line-height: 1.35 !important;
            }
            p, label, li, .stMarkdownContainer p {
                font-size: 0.96rem !important;
                line-height: 1.5 !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    """
    <style>
        @media (max-width: 768px) {
            section[data-testid="stSidebar"][aria-expanded="false"] {
                display: none !important;
                visibility: hidden !important;
                width: 0px !important;
                min-width: 0px !important;
                max-width: 0px !important;
                border: none !important;
            }
            section[data-testid="stSidebar"][aria-expanded="true"] {
                display: block !important;
                visibility: visible !important;
                width: 85vw !important;
                min-width: 240px !important;
                max-width: 320px !important;
            }
            section[data-testid="stSidebar"] * {
                word-break: normal !important;
                overflow-wrap: normal !important;
                white-space: normal !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    """
    <style>
        @media (max-width: 768px) {
            section[data-testid="stSidebar"] {
                border: none !important;
                box-shadow: none !important;
            }
            section[data-testid="stSidebar"][aria-expanded="false"],
            section[data-testid="stSidebar"][aria-expanded="false"] > div,
            section[data-testid="stSidebar"][aria-expanded="false"] * {
                display: none !important;
                width: 0px !important;
                min-width: 0px !important;
                max-width: 0px !important;
                border: none !important;
                box-shadow: none !important;
                background: transparent !important;
            }
            [data-testid="stSidebarCollapsedControl"] {
                border: none !important;
                box-shadow: none !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    """
    <style>
        @media (max-width: 768px) {
            section[data-testid="stSidebar"],
            section[data-testid="stSidebar"] > div,
            section[data-testid="stSidebar"] > div > div,
            [data-testid="stSidebarNav"],
            [data-testid="stSidebarContent"],
            [data-testid="stSidebarUserContent"] {
                border: none !important;
                border-left: none !important;
                border-right: none !important;
                box-shadow: none !important;
                outline: none !important;
            }
            section[data-testid="stSidebar"][aria-expanded="false"] {
                display: none !important;
                width: 0px !important;
                min-width: 0px !important;
                max-width: 0px !important;
                transform: translateX(-200%) !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    """
    <style>
        @media (max-width: 768px) {
            /* إخفاء السايدبار بالكامل على الموبايل عندما يكون مغلقاً أو مضغوطاً */
            section[data-testid="stSidebar"],
            [data-testid="stSidebar"] {
                position: fixed !important;
                top: 0 !important;
                left: 0 !important;
                height: 100vh !important;
                z-index: 999990 !important;
                border: none !important;
                box-shadow: none !important;
            }
            section[data-testid="stSidebar"][aria-expanded="false"],
            [data-testid="stSidebar"][aria-expanded="false"] {
                display: none !important;
                width: 0 !important;
                min-width: 0 !important;
                max-width: 0 !important;
                transform: translateX(-100%) !important;
                opacity: 0 !important;
                pointer-events: none !important;
            }
            section[data-testid="stSidebar"][aria-expanded="true"],
            [data-testid="stSidebar"][aria-expanded="true"] {
                display: block !important;
                width: 82vw !important;
                min-width: 240px !important;
                max-width: 320px !important;
                transform: translateX(0) !important;
                opacity: 1 !important;
                pointer-events: auto !important;
                background-color: rgba(255, 255, 255, 0.97) !important;
            }
            /* إزالة أي خط عمودي أو حدود فاصلة في الهيدر أو الحاويات */
            header[data-testid="stHeader"],
            [data-testid="stToolbar"],
            [data-testid="stDecoration"],
            .main .block-container {
                border-left: none !important;
                border-right: none !important;
                box-shadow: none !important;
            }
            [data-testid="stDecoration"] {
                display: none !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    """
    <style>
        /* توسيط اللوجو في منتصف الصفحة */
        .mm-logo-wrap {
            display: flex !important;
            justify-content: center !important;
            align-items: center !important;
            width: 100% !important;
            margin: 8px auto 16px auto !important;
            text-align: center !important;
        }
        .mm-logo-wrap img {
            display: block !important;
            margin: 0 auto !important;
            max-width: 380px !important;
            width: 100% !important;
            height: auto !important;
            border-radius: 14px !important;
        }
        /* ضبط الخلفية على شاشات اللابتوب والكمبيوتر */
        @media (min-width: 769px) {
            .stApp {
                background-position: center center !important;
                background-size: cover !important;
                background-repeat: no-repeat !important;
            }
            .main .block-container {
                margin-left: auto !important;
                margin-right: auto !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

if "ui_lang" not in st.session_state:
    _qp_lang = str(st.query_params.get("lang", "")).strip().lower()
    if _qp_lang in ("en", "english"):
        st.session_state.ui_lang = "English"
    elif _qp_lang in ("ar", "arabic"):
        st.session_state.ui_lang = "العربية"
    else:
        st.session_state.ui_lang = "العربية"

_top_c1, _top_c2 = st.columns([1.4, 4.6])
with _top_c1:
    _picked_lang = st.radio(
        "🌐 اللغة / Language",
        ["العربية", "English"],
        index=0 if st.session_state.ui_lang == "العربية" else 1,
        horizontal=True,
        key="top_lang_radio",
    )
    st.session_state.ui_lang = _picked_lang
    st.query_params["lang"] = "ar" if _picked_lang == "العربية" else "en"
_mm_render_outer_hero()
if st.session_state.ui_lang == "العربية":
    st.markdown(
        """
        <style>
            .stApp .block-container { direction: rtl; text-align: right; }
            .stMarkdown, .stText, label, p, h1, h2, h3, .stRadio > label { text-align: right; }
        </style>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
        <style>
            .stApp .block-container { direction: ltr; text-align: left; }
        </style>
        """,
        unsafe_allow_html=True,
    )
from auth_access import load_access_config, render_access_sidebar_and_admin, require_login

# === OUTER PAGE SHELL THEME (BLUE / CLEAN) ===
st.markdown(
    """
    <style>
        /* Hide Streamlit chrome & oversized background overlays */
        #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], header[data-testid="stHeader"] {
            background: transparent !important;
        }
        [data-testid="stAppViewContainer"]::before,
        [data-testid="stAppViewContainer"] > .main::before,
        .stApp::before,
        .mm-bg-watermark,
        .mm-hero-watermark,
        .mm-outer-hero,
        .mm-hero-banner {
            display: none !important;
            content: none !important;
            opacity: 0 !important;
        }

        /* Outer blue canvas */
        html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stAppViewContainer"] > .main {
            background:
                radial-gradient(circle at 10% 6%, rgba(29, 79, 124, 0.16) 0%, transparent 40%),
                radial-gradient(circle at 90% 12%, rgba(37, 99, 235, 0.12) 0%, transparent 42%),
                linear-gradient(180deg, #e3effa 0%, #f2f7fc 55%, #ffffff 100%) !important;
        }

        /* Main centered outer frame (soft blue instead of white) */
        .stApp .main .block-container {
            max-width: 900px !important;
            padding: 2.2rem 1.6rem 2.8rem 1.6rem !important;
            margin: 1.5rem auto !important;
            background: linear-gradient(180deg, #d7e8f6 0%, #e4eff9 100%) !important;
            border: 1px solid #b4d1ea !important;
            border-radius: 26px !important;
            box-shadow: 0 22px 52px rgba(23, 63, 99, 0.14) !important;
        }

        /* Cards & forms in unified #1d4f7c blue tint */
        .stApp .main [data-testid="stForm"],
        .stApp .main .mm-section-card {
            background: linear-gradient(180deg, #edf5fc 0%, #e3eff9 100%) !important;
            border: 1px solid #b8d4ec !important;
            border-radius: 20px !important;
            padding: 1.25rem 1.35rem !important;
            box-shadow: 0 10px 26px rgba(23, 63, 99, 0.08) !important;
        }


        /* Deep override for white boxes inside forms, inputs, selects & containers */
        .stApp .main [data-testid="stForm"],
        .stApp .main [data-testid="stForm"] > div,
        .stApp .main [data-testid="stVerticalBlockBorderWrapper"],
        .stApp .main .stTextInput > div > div,
        .stApp .main .stTextArea > div > div,
        .stApp .main [data-baseweb="base-input"],
        .stApp .main [data-baseweb="input"],
        .stApp .main [data-baseweb="input"] > div,
        .stApp .main [data-baseweb="select"] > div,
        .stApp .main [data-baseweb="textarea"] {
            background-color: #dfeefb !important;
            background: #dfeefb !important;
            color: #102e4a !important;
            border-color: #8fb8de !important;
        }

        .stApp .main [data-testid="stForm"] input,
        .stApp .main [data-testid="stForm"] textarea {
            background-color: transparent !important;
            color: #102e4a !important;
            -webkit-text-fill-color: #102e4a !important;
        }

        .stApp .main [data-testid="stForm"] input::placeholder,
        .stApp .main [data-testid="stForm"] textarea::placeholder {
            color: #4b7399 !important;
            opacity: 1 !important;
        }

        .stApp .main [data-testid="stForm"] {
            background: linear-gradient(180deg, #e7f2fc 0%, #d6e8f8 100%) !important;
            border: 1.5px solid #96bee2 !important;
            border-radius: 20px !important;
        }

        /* Blue-tinted inputs & boxes inside forms */
        .stApp .main [data-testid="stForm"] input,
        .stApp .main [data-testid="stForm"] textarea,
        .stApp .main [data-testid="stForm"] [data-baseweb="input"] > div,
        .stApp .main [data-testid="stForm"] [data-baseweb="select"] > div {
            background: #eef6fd !important;
            color: #12324f !important;
            border-color: #9ec3e3 !important;
            border-radius: 12px !important;
        }

        .stApp .main [data-testid="stForm"] button[type="submit"],
        .stApp .main .stButton > button {
            background: linear-gradient(135deg, #173f63 0%, #1d4f7c 65%, #2563eb 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 12px !important;
            font-weight: 700 !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

_cfg = load_access_config()

if not st.session_state.get("auth_user"):
    st.caption("BUILD: c7715a4")



def _mm_render_html_frame(html_str: str, height: int = 395):
    if hasattr(st, "iframe"):
        return st.iframe(html_str, height=height)
    if hasattr(st, "html"):
        return st.html(html_str)
    return components.html(html_str, height=height)

# === WELCOME SPLASH (BEAR WAVING HELLO & AUTO-DISMISS) ===
if "mm_splash_seen" not in st.session_state:
    st.session_state["mm_splash_seen"] = False

if not st.session_state.get("auth_user") and not st.session_state["mm_splash_seen"]:
    import time
    _splash_slot = st.empty()
    with _splash_slot.container():
        _mm_render_html_frame("""
            <style>
                .mm-splash-wrap {
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    justify-content: center;
                    min-height: 360px;
                    border-radius: 26px;
                    background: linear-gradient(145deg, #173f63 0%, #1d4f7c 58%, #2b6cb0 100%);
                    color: #eef6fd;
                    font-family: system-ui, -apple-system, sans-serif;
                    box-shadow: 0 20px 46px rgba(23, 63, 99, 0.24);
                    position: relative;
                    overflow: hidden;
                    animation: mmSplashLifecycle 2.55s ease-in-out forwards;
                }
                .mm-bubble {
                    background: #dfeefb;
                    color: #102e4a;
                    font-weight: 800;
                    font-size: 1.18rem;
                    padding: 0.45rem 1.25rem;
                    border-radius: 999px;
                    margin-bottom: 0.65rem;
                    box-shadow: 0 8px 20px rgba(0,0,0,0.14);
                    animation: mmPop 1.1s ease-in-out infinite;
                }
                .mm-wave-arm {
                    transform-origin: 148px 118px;
                    animation: mmWave 0.95s ease-in-out infinite;
                }
                .mm-bear-body {
                    animation: mmBob 1.9s ease-in-out infinite;
                }
                @keyframes mmWave {
                    0%, 100% { transform: rotate(0deg); }
                    25% { transform: rotate(-30deg); }
                    50% { transform: rotate(15deg); }
                    75% { transform: rotate(-26deg); }
                }
                @keyframes mmBob {
                    0%, 100% { transform: translateY(0px); }
                    50% { transform: translateY(-6px); }
                }
                @keyframes mmPop {
                    0%, 100% { transform: scale(1); }
                    50% { transform: scale(1.07); }
                }
                @keyframes mmSplashLifecycle {
                    0% { opacity: 0; transform: translateY(10px) scale(0.98); }
                    14% { opacity: 1; transform: translateY(0px) scale(1); }
                    76% { opacity: 1; transform: translateY(0px) scale(1); }
                    100% { opacity: 0; transform: translateY(-10px) scale(0.97); }
                }
            </style>
            <div class="mm-splash-wrap">
                <div class="mm-bubble">👋 Hello!</div>
                <svg width="210" height="195" viewBox="0 0 210 195" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <g class="mm-bear-body">
                        <circle cx="64" cy="54" r="22" fill="#8d6243"/>
                        <circle cx="64" cy="54" r="11" fill="#d8e9f8"/>
                        <circle cx="146" cy="54" r="22" fill="#8d6243"/>
                        <circle cx="146" cy="54" r="11" fill="#d8e9f8"/>
                        <ellipse cx="105" cy="146" rx="44" ry="38" fill="#9a6b4a"/>
                        <ellipse cx="105" cy="149" rx="26" ry="23" fill="#dfeefb"/>
                        <ellipse cx="59" cy="134" rx="15" ry="26" transform="rotate(22 59 134)" fill="#8d6243"/>
                        <g class="mm-wave-arm">
                            <ellipse cx="158" cy="108" rx="15" ry="28" transform="rotate(-25 158 108)" fill="#8d6243"/>
                            <circle cx="168" cy="84" r="13" fill="#9a6b4a"/>
                        </g>
                        <circle cx="105" cy="88" r="44" fill="#9a6b4a"/>
                        <ellipse cx="105" cy="101" rx="20" ry="14" fill="#dfeefb"/>
                        <ellipse cx="105" cy="96" rx="7" ry="5" fill="#173f63"/>
                        <circle cx="88" cy="81" r="5.5" fill="#102e4a"/>
                        <circle cx="122" cy="81" r="5.5" fill="#102e4a"/>
                        <circle cx="90" cy="79" r="2" fill="#ffffff"/>
                        <circle cx="124" cy="79" r="2" fill="#ffffff"/>
                        <path d="M96 107 Q105 115 114 107" stroke="#173f63" stroke-width="3.2" stroke-linecap="round" fill="none"/>
                    </g>
                </svg>
                <div style="margin-top:0.35rem;font-size:0.95rem;opacity:0.92;font-weight:600;">
                    Miss Mamy British Academy
                </div>
            </div>
            """, height=395)
    time.sleep(2.55)
    st.session_state["mm_splash_seen"] = True
    _splash_slot.empty()
    st.rerun()

_u = require_login(_cfg)
if not _u:
    with st.sidebar:
        _pg_ok = bool(st.secrets.get("DATABASE_URL", "")) if hasattr(st, "secrets") else False
        if _pg_ok:
            if st.session_state.get("db_last_error"):
                st.error(st.session_state["db_last_error"])
            else:
                st.caption(_bi("حالة قاعدة البيانات: متصل عبر DATABASE_URL", "PG Status: Connected via DATABASE_URL"))
        else:
            st.warning(_bi("حالة قاعدة البيانات: رابط DATABASE_URL غير مضبوط (يتم استخدام تخزين محلي مؤقت)", "PG Status: DATABASE_URL missing (using local/temp fallback)"))
    st.stop()
session_info = render_access_sidebar_and_admin(_cfg, _u)
active_class = session_info["class_name"]
_role = session_info.get("role", "teacher")
st.session_state["session_info"] = session_info
st.session_state["auth_role"] = str(_role).strip().lower()

st.markdown("<link rel=\"manifest\" href=\"manifest.json\"><link rel=\"apple-touch-icon\" href=\"icon.png\"><meta name=\"apple-mobile-web-app-capable\" content=\"yes\"><meta name=\"apple-mobile-web-app-title\" content=\"الحضانة\"><meta name=\"theme-color\" content=\"#ff4b4b\">", unsafe_allow_html=True)
if "sw_registered" not in st.session_state:
    st.session_state.sw_registered = True
    st.iframe("<script>if ('serviceWorker' in navigator) { navigator.serviceWorker.getRegistrations().then(regs => regs.forEach(r => r.update())); }</script>", height=1)

BASE_DIR = Path("/home/mariam/nursery_app")
DATA_FILE = BASE_DIR / "data.json"
import tempfile
BASE_DIR = pathlib.Path(__file__).resolve().parent
try:
    _d = BASE_DIR / "media"
    _d.mkdir(parents=True, exist_ok=True)
except Exception:
    _d = pathlib.Path(tempfile.gettempdir()) / "nursery_media"
    _d.mkdir(parents=True, exist_ok=True)


SUBJECT_MEDIA_SPECS = [
    ("french", "الفرينش", "French"),
    ("pe", "التربية البدنية (PE)", "P.E. (Physical Education)"),
    ("quran", "القرآن", "Quran"),
    ("arabic", "اللغة العربية", "Arabic"),
    ("english", "اللغة الإنجليزية", "English"),
    ("activities", "الأنشطة", "Activities"),
    ("booklet", "البوكليت", "Booklet"),
    ("circle_time", "السيركل تايم / وقت الحلقة", "Circle Time"),
]

CIRCLE_TIME_TAGS = [
    ("arabic", "عربي", "Arabic"),
    ("english", "إنجليزي", "English"),
    ("games", "ألعاب", "Games"),
    ("general", "عام / أخرى", "General"),
]

def normalize_media_item(item, default_tag="general"):
    if isinstance(item, dict):
        return {
            "url": item.get("url") or item.get("path") or item.get("data", ""),
            "tag": item.get("tag", default_tag),
            "name": item.get("name", ""),
        }
    return {"url": item, "tag": default_tag, "name": ""}

def circle_time_tag_label(tag):
    labels = {k: _bi(ar, en) for k, ar, en in CIRCLE_TIME_TAGS}
    return labels.get(tag, _bi("عام / أخرى", "General"))

def append_circle_time_media(report_dict, media_kind, refs, tag):
    key = "circle_time_photos" if media_kind == "img" else "circle_time_videos"
    existing = [normalize_media_item(x) for x in report_dict.get(key, [])]
    seen = {x.get("url") for x in existing if x.get("url")}
    for ref in refs:
        url = ref if isinstance(ref, str) else ref.get("url", "")
        name = "" if isinstance(ref, str) else ref.get("name", "")
        if url and url not in seen:
            existing.append({"url": url, "tag": tag or "general", "name": name})
            seen.add(url)
    report_dict[key] = existing

def filter_circle_time_media(items, selected_tag="all"):
    norm = [normalize_media_item(x) for x in (items or [])]
    if not selected_tag or selected_tag == "all":
        return norm
    return [x for x in norm if x.get("tag", "general") == selected_tag]

def _merge_media_list(prev_items, new_items):
    out = []
    seen = set()
    for item in list(prev_items or []) + list(new_items or []):
        key = item.get("url") or item.get("path") or str(item) if isinstance(item, dict) else str(item)
        if key and key not in seen:
            seen.add(key)
            out.append(item)
    return out

def merge_subject_media(prev_media, base_media, uploads_by_subj, save_fn, cid, rdate):
    prev_media = dict(prev_media or {})
    base_media = dict(base_media or {})
    try:
        _db_m = (st.session_state.get("db") or {}).get("media", {})
        if isinstance(_db_m, dict):
            _stored = (_db_m.get(str(cid)) or _db_m.get(cid) or {})
            if isinstance(_stored, dict):
                _stored_day = _stored.get(str(rdate)) or _stored.get(rdate)
                if isinstance(_stored_day, dict):
                    for _k, _v in _stored_day.items():
                        if _v and not prev_media.get(_k):
                            prev_media[_k] = _v
    except Exception:
        pass
    merged = {
        "booklet_photos": _merge_media_list(prev_media.get("booklet_photos", []), base_media.get("booklet_photos", [])),
        "activity_videos": _merge_media_list(prev_media.get("activity_videos", []), base_media.get("activity_videos", [])),
        "booklet_videos": _merge_media_list(prev_media.get("booklet_videos", []), base_media.get("booklet_videos", [])),
        "extra_photos": _merge_media_list(prev_media.get("extra_photos", []), base_media.get("extra_photos", [])),
        "bump_photos": _merge_media_list(prev_media.get("bump_photos", []), base_media.get("bump_photos", [])),
    }
    for key, _, _ in SUBJECT_MEDIA_SPECS:
        u_imgs, u_vids = uploads_by_subj.get(key, ([], []))
        s_imgs = save_fn(u_imgs, f"{cid}_{rdate}_{key}_img") if u_imgs else []
        s_vids = save_fn(u_vids, f"{cid}_{rdate}_{key}_vid") if u_vids else []
        ik, vk = f"{key}_photos", f"{key}_videos"
        merged[ik] = list(dict.fromkeys(list(prev_media.get(ik, [])) + list(s_imgs)))
        merged[vk] = list(dict.fromkeys(list(prev_media.get(vk, [])) + list(s_vids)))
    return merged

from db_store import Save_uploads, _get_pg_url, _cached_pg_conn, _get_pg_conn, _get_sqlite_conn, _cached_pg_read, Load_db, Save_db

def Init_state():
    if "db" not in st.session_state:
        st.session_state.db = Load_db()
    st.session_state.db.setdefault("children", {})
    st.session_state.db.setdefault("reports", {})
    st.session_state.db.setdefault("media", {})
    if "child_reports" not in st.session_state:
        st.session_state.child_reports = {}

# === MISS_MAMY_DAILY_DIARY_CARD_START ===
# === MISS_MAMY_UNIFIED_DAILY_REPORT_START ===
def _mm_extract_report_sections(cid, rdate=None, rep_text=None):
    import re
    db = st.session_state.get("db", {}) if isinstance(st.session_state.get("db"), dict) else {}
    reports = db.get("reports", {}) if isinstance(db.get("reports"), dict) else {}
    raw_rep = reports.get(cid, {})
    if isinstance(raw_rep, dict) and rdate and rdate in raw_rep and isinstance(raw_rep[rdate], dict):
        rep = raw_rep[rdate]
    elif isinstance(raw_rep, tuple):
        rep = raw_rep[0] if (raw_rep and isinstance(raw_rep[0], dict)) else {}
    elif isinstance(raw_rep, dict):
        rep = raw_rep
    else:
        rep = {}

    raw_bundle = st.session_state.get("child_reports", {}).get(cid, {}) if isinstance(st.session_state.get("child_reports", {}), dict) else {}
    if isinstance(raw_bundle, tuple):
        bundle = raw_bundle[0] if (raw_bundle and isinstance(raw_bundle[0], dict)) else {}
    elif isinstance(raw_bundle, dict):
        bundle = raw_bundle
    else:
        bundle = {}

    merged = {}
    for src_d in (bundle, rep):
        if isinstance(src_d, dict):
            merged.update(src_d)

    txt = str(rep_text or merged.get("report_text") or merged.get("text") or "")

    def _find_line(patterns):
        for pat in patterns:
            m = re.search(pat, txt, flags=re.I | re.M)
            if m:
                return m.group(1).strip()
        return ""

    meals_detail = {}
    for meal in ("Breakfast", "Lunch", "Snack"):
        m_dict = merged.get("meals_detail") or merged.get("meals") or {}
        entry = m_dict.get(meal) if isinstance(m_dict, dict) else None
        if isinstance(entry, dict):
            ate = entry.get("ate") or entry.get("eaten") or entry.get("items") or "-"
            not_ate = entry.get("not_ate") or entry.get("left") or entry.get("skipped") or "-"
            source = entry.get("source") or entry.get("from") or "Lunchbox / Nursery"
        else:
            line = _find_line([rf"{meal}\s*[:\-]\s*(.+)"])
            src_line = line or str(entry or "")
            source = "Lunchbox" if "lunchbox" in src_line.lower() else ("Nursery" if "nursery" in src_line.lower() else "Lunchbox / Nursery")
            ate = src_line or "-"
            not_ate = _find_line([rf"(?:did not eat|left|skipped|مكلش|لم يأكل)[^\n]*{meal}[^\n:]*[:\-]?\s*(.+)"]) or "-"
        meals_detail[meal] = {"ate": ate, "not_ate": not_ate, "source": source}

    studies = (
        merged.get("studies")
        or merged.get("study")
        or merged.get("lessons")
        or _find_line([r"(?:studies|study|lessons|الدراسة|الواجبات)\s*[:\-]\s*(.+)"])
        or "-"
    )
    toilet = (
        merged.get("toilet")
        or merged.get("potty")
        or merged.get("diaper")
        or _find_line([r"(?:toilet|potty|diaper|التويلت|الحمام)\s*[:\-]\s*(.+)"])
        or "-"
    )
    return meals_detail, str(studies), str(toilet)

def _mm_render_parent_daily_report(cid, child_name, rdate, rep_text, media_info=None, show_card=True):
    import html as _html
    title_ar = f"📋 التقرير اليومي — {child_name} ({rdate})"
    title_en = f"📋 Daily Report — {child_name} ({rdate})"
    st.subheader(_bi(title_ar, title_en) if "_bi" in globals() else title_en)

    st.markdown(
        """
        <style>
          .mm-daily-report-anchor { display: none; }
          .mm-daily-report-anchor + div[data-testid="stVerticalBlockBorderWrapper"],
          .mm-daily-report-anchor + div[data-testid="stVerticalBlockBorderWrapper"] > div {
            background: linear-gradient(160deg, #e7f2fc 0%, #d6e8f8 55%, #dfeefb 100%) !important;
            border: 2px solid #8fb8de !important;
            border-radius: 24px !important;
            box-shadow: 0 14px 32px rgba(23, 63, 99, 0.12) !important;
          }
          .mm-report-sections-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 12px;
            margin: 10px 0 6px;
          }
          .mm-section-box {
            border-radius: 18px;
            padding: 13px 15px;
            color: #102e4a;
            box-shadow: 0 8px 20px rgba(23, 63, 99, 0.09);
          }
          .mm-box-breakfast { background: linear-gradient(145deg, #fff5e6 0%, #ffe0b8 100%); border: 1.5px solid #f59e0b; }
          .mm-box-lunch     { background: linear-gradient(145deg, #e6f3ff 0%, #c9e3fc 100%); border: 1.5px solid #2b8ac6; }
          .mm-box-snack     { background: linear-gradient(145deg, #fdebf5 0%, #f8d0e7 100%); border: 1.5px solid #d95d9b; }
          .mm-box-studies   { background: linear-gradient(145deg, #eaf7f0 0%, #cdeed9 100%); border: 1.5px solid #2f9e6e; }
          .mm-box-toilet    { background: linear-gradient(145deg, #efeaff 0%, #dbd2fc 100%); border: 1.5px solid #6d5dfc; }
          .mm-box-title     { font-size: 13px; font-weight: 800; margin-bottom: 6px; }
          .mm-box-line      { font-size: 13px; font-weight: 600; line-height: 1.45; margin-top: 3px; }
        </style>
        <div class="mm-daily-report-anchor"></div>
        """,
        unsafe_allow_html=True,
    )

    meals_detail, studies, toilet = _mm_extract_report_sections(cid, rdate=rdate, rep_text=rep_text)

    with st.container(border=True):
        if show_card and "Render_daily_diary_card" in globals():
            Render_daily_diary_card(cid, child_name, rdate=rdate, rep_text=rep_text, read_only=True, allow_edit=False)

        st.markdown(
            f"""
            <div class="mm-report-sections-grid">
              <div class="mm-section-box mm-box-breakfast">
                <div class="mm-box-title">🌅 Breakfast ({_html.escape(meals_detail["Breakfast"]["source"])})</div>
                <div class="mm-box-line">✅ Ate: {_html.escape(meals_detail["Breakfast"]["ate"])}</div>
                <div class="mm-box-line">⏳ Did not eat: {_html.escape(meals_detail["Breakfast"]["not_ate"])}</div>
              </div>
              <div class="mm-section-box mm-box-lunch">
                <div class="mm-box-title">☀️ Lunch ({_html.escape(meals_detail["Lunch"]["source"])})</div>
                <div class="mm-box-line">✅ Ate: {_html.escape(meals_detail["Lunch"]["ate"])}</div>
                <div class="mm-box-line">⏳ Did not eat: {_html.escape(meals_detail["Lunch"]["not_ate"])}</div>
              </div>
              <div class="mm-section-box mm-box-snack">
                <div class="mm-box-title">🍎 Snack ({_html.escape(meals_detail["Snack"]["source"])})</div>
                <div class="mm-box-line">✅ Ate: {_html.escape(meals_detail["Snack"]["ate"])}</div>
                <div class="mm-box-line">⏳ Did not eat: {_html.escape(meals_detail["Snack"]["not_ate"])}</div>
              </div>
              <div class="mm-section-box mm-box-studies">
                <div class="mm-box-title">📚 Studies</div>
                <div class="mm-box-line">{_html.escape(studies)}</div>
              </div>
              <div class="mm-section-box mm-box-toilet">
                <div class="mm-box-title">🚽 Toilet</div>
                <div class="mm-box-line">{_html.escape(toilet)}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        _mm_db_media = (st.session_state.get("db") or {}).get("media", {})
        if not isinstance(media_info, dict) or not any(media_info.get(k) for k in ("bump_photos", "booklet_photos", "extra_photos")):
            _cand = None
            if isinstance(_mm_db_media, dict):
                _c_by_cid = _mm_db_media.get(str(cid)) or _mm_db_media.get(cid)
                if isinstance(_c_by_cid, dict):
                    _cand = _c_by_cid.get(str(rdate)) or _c_by_cid.get(rdate)
                if _cand is None:
                    _cand = _mm_db_media.get(f"{cid}_{rdate}") or _mm_db_media.get(f"{cid}:{rdate}")
            if isinstance(_cand, dict):
                media_info = _cand
        if isinstance(media_info, dict):
            for p_img in _media_urls(media_info.get("bump_photos", [])):
                _safe_show_image(p_img, f"Incident / Bump Photo — {_media_name(p_img)}")
            extra_imgs = list(media_info.get("booklet_photos", [])) + list(media_info.get("extra_photos", []))
            for p_img in _media_urls(extra_imgs):
                _safe_show_image(p_img, _media_name(p_img))
# === MISS_MAMY_UNIFIED_DAILY_REPORT_END ===


def Render_daily_diary_card(cid, child_name="Child", rdate=None, rep_text=None, read_only=True, allow_edit=False):
    db = st.session_state.get("db", {})
    reports = db.get("reports", {})
    raw_rep = reports.get(cid, {}) if isinstance(reports, dict) else {}
    if isinstance(raw_rep, tuple):
        rep = raw_rep[0] if (raw_rep and isinstance(raw_rep[0], dict)) else {}
    elif isinstance(raw_rep, dict):
        rep = raw_rep
    else:
        rep = {}

    raw_bundle = st.session_state.get("child_reports", {}).get(cid, {}) if isinstance(st.session_state.get("child_reports", {}), dict) else {}
    if isinstance(raw_bundle, tuple):
        bundle = raw_bundle[0] if (raw_bundle and isinstance(raw_bundle[0], dict)) else {}
    elif isinstance(raw_bundle, dict):
        bundle = raw_bundle
    else:
        bundle = {}

    default_mood = rep.get("mood") or bundle.get("mood") or "Happy 😊"
    default_meals = rep.get("meals") or bundle.get("meals") or "Breakfast, Lunch, Snack"
    default_nap = rep.get("nap") or bundle.get("nap") or "1:15 PM - 2:45 PM"
    default_stars = int(rep.get("stars", bundle.get("stars", 24)) or 24)
    default_note = rep.get("teacher_note") or bundle.get("teacher_note") or "Super Kid today!"

    import html as _html

    meal_slots = {"Breakfast": "", "Lunch": "", "Snack": ""}
    raw_meals_obj = rep.get("meals_breakdown") or bundle.get("meals_breakdown") or default_meals
    if isinstance(raw_meals_obj, dict):
        for k in meal_slots:
            v = raw_meals_obj.get(k) or raw_meals_obj.get(k.lower())
            if v:
                meal_slots[k] = str(v).strip()
    else:
        parts = [p.strip() for p in str(raw_meals_obj).split(",") if p.strip()]
        keys = list(meal_slots.keys())
        for idx, part in enumerate(parts):
            matched = next((k for k in keys if part.lower().startswith(k.lower())), None)
            if matched:
                meal_slots[matched] = part
            elif idx < len(keys) and not meal_slots[keys[idx]]:
                meal_slots[keys[idx]] = part
    for k in meal_slots:
        if not meal_slots[k]:
            meal_slots[k] = k

    st.markdown("""
    <style>
      .mm-diary-grid { display:flex; gap:10px; flex-wrap:wrap; margin:8px 0 12px; }
      .mm-pill-card {
        flex:1 1 170px; background:#F7FBFF; border:2px solid rgba(43,138,198,0.22);
        border-radius:18px; padding:10px 14px; color:#1D4F7C;
      }
      .mm-pill-title { font-size:12px; opacity:0.8; font-weight:700; }
      .mm-pill-val { font-size:15px; font-weight:800; margin-top:2px; }
      .mm-meals-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(175px, 1fr)); gap:10px; margin:6px 0 12px; }
      .mm-meal-box {
        border-radius:18px; padding:11px 14px; color:#102e4a;
        box-shadow:0 8px 18px rgba(23, 63, 99, 0.08);
      }
      .mm-meal-breakfast { background:linear-gradient(145deg, #fff4e5 0%, #ffe3c2 100%); border:1.5px solid #f59e0b; }
      .mm-meal-lunch     { background:linear-gradient(145deg, #e7f3ff 0%, #cfe6fc 100%); border:1.5px solid #2b8ac6; }
      .mm-meal-snack     { background:linear-gradient(145deg, #fcebf4 0%, #f8d4e8 100%); border:1.5px solid #d95d9b; }
      .mm-meal-label { font-size:12px; font-weight:800; opacity:0.88; margin-bottom:3px; }
      .mm-meal-text  { font-size:14px; font-weight:700; line-height:1.35; }
      .mm-star-badge {
        display:inline-block; background:linear-gradient(135deg,#F58220,#EA5B9B);
        color:#fff; font-weight:800; padding:4px 12px; border-radius:999px;
      }
    </style>
    """, unsafe_allow_html=True)

    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
        with c1:
            st.markdown(f"### 📒 Daily Diary — {_html.escape(str(child_name))}")
            st.caption("Super Kid • اليوم بطل الحضانة")
        with c2:
            st.markdown(f"<div style='text-align:right'><span class='mm-star-badge'>⭐ {default_stars} Stars</span></div>", unsafe_allow_html=True)

        st.markdown(f"""
        <div class="mm-diary-grid">
          <div class="mm-pill-card"><div class="mm-pill-title">😊 Mood</div><div class="mm-pill-val">{_html.escape(str(default_mood))}</div></div>
          <div class="mm-pill-card"><div class="mm-pill-title">😴 Nap Time</div><div class="mm-pill-val">{_html.escape(str(default_nap))}</div></div>
        </div>
        <div class="mm-meals-grid">
          <div class="mm-meal-box mm-meal-breakfast"><div class="mm-meal-label">🌅 Breakfast</div><div class="mm-meal-text">{_html.escape(meal_slots["Breakfast"])}</div></div>
          <div class="mm-meal-box mm-meal-lunch"><div class="mm-meal-label">☀️ Lunch</div><div class="mm-meal-text">{_html.escape(meal_slots["Lunch"])}</div></div>
          <div class="mm-meal-box mm-meal-snack"><div class="mm-meal-label">🍎 Snack</div><div class="mm-meal-text">{_html.escape(meal_slots["Snack"])}</div></div>
        </div>
        """, unsafe_allow_html=True)

        st.info(f"💬 Teacher's Note: {default_note}")

        _si = st.session_state.get("session_info") or globals().get("session_info") or {}
        _auth_u = st.session_state.get("auth_user")
        _auth_role = _auth_u.get("role") if isinstance(_auth_u, dict) else ""
        _role_now = str(
            st.session_state.get("auth_role")
            or _auth_role
            or (_si.get("role") if isinstance(_si, dict) else "")
            or globals().get("_role")
            or ("parent" if read_only else "")
        ).strip().lower()
        _is_parent_view = bool(read_only) or (_role_now in ("", "parent", "user"))
        _cur_page = str(st.session_state.get("Page") or globals().get("Page") or "").strip()
        _in_parents_page = ("Parents Page" in _cur_page)
        _can_edit = bool(allow_edit) and (not bool(read_only)) and (not _in_parents_page) and (_role_now in ("owner", "admin", "teacher", "assistant"))
        if not _can_edit:
            pass
        else:
            with st.expander("Update Today's Diary / تحديث اليومية"):

                m_col, s_col = st.columns([2, 1])
                mood = m_col.selectbox(
                    "Mood",
                    ["Happy 😊", "Calm 😌", "Energetic 🤩", "Sleepy 😴"],
                    index=["Happy 😊", "Calm 😌", "Energetic 🤩", "Sleepy 😴"].index(default_mood)
                    if default_mood in ["Happy 😊", "Calm 😌", "Energetic 🤩", "Sleepy 😴"] else 0,
                    key=f"mm_mood_{cid}",
                )
                stars = s_col.number_input("Stars Bank", min_value=0, max_value=999, value=default_stars, key=f"mm_stars_{cid}")
                meals = st.text_input("Meals", value=default_meals, key=f"mm_meals_{cid}")
                nap = st.text_input("Nap Time", value=default_nap, key=f"mm_nap_{cid}")
                note = st.text_area("Teacher's Note", value=default_note, key=f"mm_note_{cid}")

                if st.button("Save Diary", key=f"mm_save_diary_{cid}"):
                    db.setdefault("reports", {}).setdefault(cid, {}).update({
                        "mood": mood, "stars": int(stars), "meals": meals, "nap": nap, "teacher_note": note
                    })
                    _mm_persist_db(db)
                    st.success("Saved!")
                    st.rerun()
# === MISS_MAMY_DAILY_DIARY_CARD_END ===

# === MISS_MAMY_STARS_HELPER_START ===
def _mm_apply_nav_param():
    nav = st.query_params.get("mm_nav")
    if not nav:
        return
    nav = str(nav).strip().lower()
    st.session_state["mm_active_nav"] = nav
    page_map = {
        "home": "👨‍👩‍👧 Parents Page",
        "diary": "👨‍👩‍👧 Parents Page",
        "photos": "👨‍👩‍👧 Parents Page",
        "games": "👨‍👩‍👧 Parents Page",
        "chat": "👩‍🏫 Teachers Page",
    }
    target_page = page_map.get(nav)
    if target_page and "Page" in st.session_state:
        st.session_state["Page"] = target_page

def Render_teacher_star_controls(cid, child_name="Child"):
    cid, child_name = _mm_resolve_child(cid, child_name)
    db = st.session_state.setdefault("db", {})
    reports = db.setdefault("reports", {})
    rep = reports.setdefault(cid, {})
    cur_stars = int(rep.get("stars", 24) or 24)

    with st.container(border=True):
        c_info, c_b1, c_b2, c_b3 = st.columns([3, 1, 1, 1])
        c_info.markdown(f"⭐ **Star Bank — {child_name}:** `{cur_stars}`")
        if c_b1.button("+1 ⭐", key=f"mm_add1_{cid}", use_container_width=True):
            rep["stars"] = cur_stars + 1
            _mm_persist_db(db)
            st.rerun()
        if c_b2.button("+5 ⭐", key=f"mm_add5_{cid}", use_container_width=True):
            rep["stars"] = cur_stars + 5
            _mm_persist_db(db)
            st.rerun()
        if c_b3.button("-1", key=f"mm_sub1_{cid}", use_container_width=True):
            rep["stars"] = max(0, cur_stars - 1)
            _mm_persist_db(db)
            st.rerun()
# === MISS_MAMY_STARS_HELPER_END ===

# === MISS_MAMY_INTERACTIVE_HUB_START ===
def Render_kid_avatar_and_hero(cid, child_name="Child"):
    cid, child_name = _mm_resolve_child(cid, child_name)
    db = st.session_state.setdefault("db", {})
    children = db.setdefault("children", {})
    info = children.setdefault(cid, {})

    avatars = {
        "🐻 Bear": "🐻",
        "🐰 Bunny": "🐰",
        "🦊 Fox": "🦊",
        "🦁 Lion": "🦁",
        "🐼 Panda": "🐼",
    }
    current_avatar = info.get("avatar", "🐻 Bear")

    with st.container(border=True):
        c1, c2 = st.columns([2.5, 1.5])
        with c1:
            st.markdown(f"### 🌟 Welcome, {child_name}!")
            st.caption("Miss Mamy British Academy • Super Kid Badge Active")
        with c2:
            chosen = st.selectbox(
                "Kid Avatar",
                list(avatars.keys()),
                index=list(avatars.keys()).index(current_avatar) if current_avatar in avatars else 0,
                key=f"mm_avatar_{cid}",
            )
            if chosen != current_avatar:
                info["avatar"] = chosen
                _mm_persist_db(db)
                st.rerun()

def Render_active_nav_mini_game(cid, child_name="Child"):
    cid, child_name = _mm_resolve_child(cid, child_name)
    nav = str(st.session_state.get("mm_active_nav", "")).strip().lower()
    if nav not in ("games", "diary", "photos"):
        return

    with st.container(border=True):
        if nav == "games":
            st.markdown(f"### 🎯 Mini Play Corner — {child_name}")
            ans = st.radio("🍎🍎 + 🍎🍎🍎 = ?", ["4", "5", "6"], horizontal=True, key=f"mm_quiz_{cid}")
            if ans == "5":
                st.success("Great job! 2 + 3 = 5 ⭐")
        elif nav == "diary":
            st.markdown(f"### 📌 Quick Diary Focus — {child_name}")
            st.caption("Opened from mobile bottom bar (`?mm_nav=diary`).")
        elif nav == "photos":
            st.markdown(f"### 🖼️ Gallery Shortcut — {child_name}")
            st.caption("Scroll down to view today's uploaded photos & videos from Supabase.")
# === MISS_MAMY_INTERACTIVE_HUB_END ===

# === MISS_MAMY_PLAY_ZONE_START ===
def Render_play_zone_activities(cid, child_name="Child"):
    cid, child_name = _mm_resolve_child(cid, child_name)
    state_key = f"mm_active_game_{cid}"
    active = st.session_state.get(state_key)
    if not active:
        return

    db = st.session_state.setdefault("db", {})
    reports = db.setdefault("reports", {})
    rep = reports.setdefault(cid, {})

    with st.container(border=True):
        top_l, top_r = st.columns([4, 1])
        top_l.markdown(f"### 🎯 Play Activity — {child_name}")
        if top_r.button("✖ Close", key=f"mm_close_game_{cid}", use_container_width=True):
            st.session_state[state_key] = None
            st.rerun()

        if active == "counting":
            st.write("🍎🍎 + 🍎🍎🍎 = ?")
            choice = st.radio("Pick the right answer:", ["4", "5", "6"], horizontal=True, key=f"mm_cnt_ans_{cid}")
            if st.button("Check & Earn +1 ⭐", key=f"mm_cnt_chk_{cid}"):
                if choice == "5":
                    rep["stars"] = int(rep.get("stars", 24) or 24) + 1
                    _mm_persist_db(db)
                    st.success("Awesome! +1 Star added to Star Bank.")
                    st.rerun()
                else:
                    st.warning("Try again! Count all the apples.")

        elif active == "coloring":
            color = st.color_picker("Pick a crayon color for today's butterfly 🦋", "#EA5B9B", key=f"mm_clr_{cid}")
            st.markdown(
                f"<div style='height:72px;border-radius:18px;background:{color};"
                f"display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;'>"
                f"🦋 {child_name}'s Magic Color Preview</div>",
                unsafe_allow_html=True,
            )

        elif active == "match":
            st.write("Match the animal with its sound:")
            pair = st.selectbox("Select pair", ["🐶 Dog — Woof", "🐱 Cat — Meow", "🐮 Cow — Moo"], key=f"mm_match_{cid}")
            st.info(f"Selected: {pair}")

        elif active == "stories":
            story = st.selectbox(
                "Choose a bedtime story",
                [
                    "🌙 The Little Cloud Who Loved Blue",
                    "🐻 Barnaby Bear's Counting Picnic",
                    "⭐ The Star That Visited Miss Mamy",
                ],
                key=f"mm_story_{cid}",
            )
            st.write(f"🎧 Now reading: **{story}** for {child_name}.")
# === MISS_MAMY_PLAY_ZONE_END ===

# === MISS_MAMY_DIARY_EXPORT_START ===
def _mm_current_child_pair():
    db = st.session_state.get("db", {})
    children = db.get("children", {}) if isinstance(db, dict) else {}
    cid = (
        st.session_state.get("mm_selected_child_id")
        or st.session_state.get("active_child_id")
        or st.session_state.get("selected_child")
    )
    if not cid and isinstance(children, dict) and children:
        cid = next(iter(children.keys()))
    cid = str(cid or "child_1")
    info = children.get(cid, {}) if isinstance(children, dict) else {}
    cname = (
        info.get("name")
        or st.session_state.get("mm_selected_child_name")
        or "Child"
    )
    return cid, str(cname)


# === MISS_MAMY_RESOLVE_CHILD_FALLBACK ===
if "_mm_resolve_child" not in globals():
    def _mm_resolve_child(cid=None, child_name="Child"):
        db = st.session_state.get("db", {})
        children = db.get("children", {}) if isinstance(db, dict) else {}
        resolved_cid = str(
            cid
            or st.session_state.get("mm_selected_child_id")
            or st.session_state.get("active_child_id")
            or (next(iter(children.keys())) if isinstance(children, dict) and children else "child_1")
        )
        info = children.get(resolved_cid, {}) if isinstance(children, dict) else {}
        resolved_name = str(
            child_name
            or info.get("name")
            or st.session_state.get("mm_selected_child_name")
            or "Child"
        )
        return resolved_cid, resolved_name


def Render_daily_diary_export(cid, child_name="Child"):
    cid, child_name = _mm_resolve_child(cid, child_name)
    db = st.session_state.get("db", {})
    rep = db.get("reports", {}).get(cid, {}) if isinstance(db, dict) else {}
    avatar = db.get("children", {}).get(cid, {}).get("avatar", "🐻 Bear")

    mood = rep.get("mood", "Happy 😊")
    meals = rep.get("meals", "Breakfast, Lunch, Snack")
    nap = rep.get("nap", "1:15 PM - 2:45 PM")
    stars = int(rep.get("stars", 24) or 24)
    note = rep.get("teacher_note", "Super Kid today!")

    summary = (
        f"Miss Mamy British Academy — Daily Diary\n"
        f"Child: {child_name} ({avatar})\n"
        f"Stars Bank: {stars}\n"
        f"Mood: {mood}\n"
        f"Meals: {meals}\n"
        f"Nap Time: {nap}\n"
        f"Teacher's Note: {note}\n"
    )
    st.download_button(
        "⬇️ Export Daily Diary (.txt)",
        data=summary.encode("utf-8"),
        file_name=f"daily_diary_{cid}.txt",
        mime="text/plain",
        key=f"mm_dl_diary_{cid}",
    )
# === MISS_MAMY_DIARY_EXPORT_END ===

# === MISS_MAMY_PERSIST_HELPER_START ===
def _mm_persist_db(db=None):
    payload = db if isinstance(db, dict) else st.session_state.get("db", {})
    save_fn = globals().get("Save_db")
    if callable(save_fn):
        try:
            save_fn(payload)
            st.session_state["mm_last_save_ok"] = True
            return True
        except Exception as exc:
            st.session_state["mm_last_save_ok"] = False
            st.session_state["mm_last_save_err"] = str(exc)
            return False
    return False
# === MISS_MAMY_PERSIST_HELPER_END ===

def Get_child_bundle(cid):
    if cid not in st.session_state.child_reports:
        al, bl, cl, ml, mhl = Activitylog(), Bookletlog(), Circletimelog(), Meallog(), Monthlyhighlightslog()
        ch = st.session_state.db["children"].get(cid, {})
        ml.Setitemsinfo(Bottlecolors=ch.get("bottle_colors"), Lunchboxcolor=ch.get("lunchbox_colors"))
        dr = Dailyreport(al, bl, cl, ml, mhl)
        st.session_state.child_reports[cid] = (al, bl, cl, ml, mhl, dr)
    return st.session_state.child_reports[cid]

Init_state()


st.markdown("""
<!-- MISS_MAMY_KIDS_THEME_START -->
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@500;700;800&family=Fredoka:wght@500;600;700&display=swap');

:root {
  --mm-blue: #2B8AC6;
  --mm-navy: #1D4F7C;
  --mm-pink: #EA5B9B;
  --mm-green: #7CB342;
  --mm-orange: #F58220;
  --mm-mint: #E8F7EE;
  --mm-sky: #EAF5FC;
}

.stApp {
  background:
    radial-gradient(circle at 8% 8%, rgba(29, 79, 124, 0.10), transparent 34%),
    radial-gradient(circle at 92% 12%, rgba(201, 86, 139, 0.10), transparent 32%),
    linear-gradient(180deg, #f7fafe 0%, #fdf8fb 55%, #f2f6fb 100%) !important;
  color: #111827 !important;
}

[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #E2F2FC 0%, #FFF6EC 55%, #FCEEF5 100%) !important;
  border-right: 2px solid rgba(43, 138, 198, 0.22) !important;
}

h1, h2, h3 {
  color: var(--mm-navy) !important;
  font-weight: 700 !important;
}

div[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stExpander"] {
  background: rgba(255, 255, 255, 0.94) !important;
  border-radius: 24px !important;
  border: 2px solid rgba(43, 138, 198, 0.18) !important;
  box-shadow: 0 10px 24px rgba(29, 79, 124, 0.07) !important;
}

.stButton > button,
.stDownloadButton > button {
  background: linear-gradient(135deg, var(--mm-blue) 0%, #38A3E0 100%) !important;
  color: #FFFFFF !important;
  border: none !important;
  border-radius: 999px !important;
  font-weight: 700 !important;
  padding: 0.58rem 1.45rem !important;
  box-shadow: 0 6px 14px rgba(43, 138, 198, 0.28) !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
  background: linear-gradient(135deg, var(--mm-orange) 0%, var(--mm-pink) 100%) !important;
  transform: translateY(-1px);
}

[data-testid="stImage"] img {
  border-radius: 20px !important;
  border: 3px solid #FFFFFF !important;
  box-shadow: 0 8px 20px rgba(29, 79, 124, 0.12) !important;
}

[data-testid="stVideo"] video {
  border-radius: 20px !important;
  border: 3px solid rgba(124, 179, 66, 0.5) !important;
}

.mm-mobile-nav {
  position: fixed;
  left: 12px;
  right: 12px;
  bottom: 10px;
  z-index: 999;
  display: flex;
  justify-content: space-around;
  background: rgba(255, 255, 255, 0.96);
  border: 2px solid rgba(43, 138, 198, 0.25);
  border-radius: 24px;
  padding: 8px 10px;
  box-shadow: 0 10px 26px rgba(29, 79, 124, 0.16);
  font-size: 12px;
  font-weight: 700;
  color: var(--mm-navy);
}
.mm-mobile-nav span {
  padding: 4px 10px;
  border-radius: 999px;
  background: var(--mm-sky);
}
@media (min-width: 900px) {
  .mm-mobile-nav { display: none; }
}
</style>
<div class="mm-mobile-nav">
  <a href="?mm_nav=home" target="_self">🏠 Home</a>
  <a href="?mm_nav=games" target="_self">🎮 Games</a>
  <a href="?mm_nav=photos" target="_self">🖼️ Photos</a>
  <a href="?mm_nav=chat" target="_self">💬 Chat</a>
  <a href="?mm_nav=diary" target="_self">⭐ Diary</a>
</div>
<!-- MISS_MAMY_KIDS_THEME_END -->
""", unsafe_allow_html=True)

st.markdown("""

""", unsafe_allow_html=True)

_role_pages = {
    "owner": ["👑 Nursery Owners (Children)", "👩‍🏫 Teachers Page", "👨‍👩‍👧 Parents Page", "🎉 Events & Parties", "🆕 New Children Requests"],
    "teacher": ["👩‍🏫 Teachers Page", "🎉 Events & Parties"],
    "assistant": ["👩‍🏫 Teachers Page"],
    "parent": ["👨‍👩‍👧 Parents Page", "🎉 Events & Parties"],
}
_role_key = str(_role).strip().lower()
_allowed_pages = list(_role_pages.get(_role_key, ["👨‍👩‍👧 Parents Page", "🎉 Events & Parties"]))
if "🎉 Events & Parties" not in _allowed_pages:
    _allowed_pages.append("🎉 Events & Parties")
if "ui_lang" not in st.session_state:
    _qp_lang = str(st.query_params.get("lang", "")).strip().lower()
    if _qp_lang in ("en", "english"):
        st.session_state.ui_lang = "English"
    elif _qp_lang in ("ar", "arabic"):
        st.session_state.ui_lang = "العربية"
    else:
        st.session_state.ui_lang = "العربية"
ui_lang = st.sidebar.radio("🌐 Language / اللغة", ["العربية", "English"], index=0 if st.session_state.ui_lang == "العربية" else 1, key="ui_lang_radio")
st.session_state.ui_lang = ui_lang
if st.sidebar.button("🎉 Events & Parties", key="sb_events_gallery_btn", use_container_width=True):
    st.session_state.active_page = "🎉 Events & Parties"
    st.session_state.pages_bar_open = True
    st.rerun()
st.query_params["lang"] = "ar" if ui_lang == "العربية" else "en"
_is_ar = (ui_lang == "العربية")

if "pages_bar_open" not in st.session_state:
    st.session_state.pages_bar_open = True
if "active_page" not in st.session_state or st.session_state.active_page not in _allowed_pages:
    st.session_state.active_page = _allowed_pages[0]

_bar_toggle_label = _bi("☰ شريط الصفحات", "☰ Pages Bar")
if st.button(_bar_toggle_label, key="toggle_pages_bar_btn"):
    st.session_state.pages_bar_open = not st.session_state.pages_bar_open

if st.session_state.pages_bar_open:
    _cols = st.columns(max(1, len(_allowed_pages)))
    for _idx, _pg in enumerate(_allowed_pages):
        _is_sel = (st.session_state.active_page == _pg)
        with _cols[_idx]:
            if st.button(
                ("✔ " if _is_sel else "") + _pg,
                key=f"nav_btn_{_idx}_{str(_role)}",
                use_container_width=True,
                type="primary" if _is_sel else "secondary",
            ):
                st.session_state.active_page = _pg
                st.rerun()

Page = st.session_state.active_page

if Page == "👑 Nursery Owners (Children)" and str(_role).strip().lower() != "owner":
    st.error(_bi("هذه الصفحة مخصصة لصاحب الحضانة فقط.", "This page is restricted to the Nursery Owner only."))
    st.stop()

if Page == "👑 Nursery Owners (Children)":
    st.subheader(_bi("إضافة وإدارة الأطفال", "Add & Manage Children"))
    with st.form("add_child_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            cname = st.text_input(_bi("اسم الطفل", "Child Name"), placeholder=_bi("آدم أحمد", "Adam Ahmed"))
            cgroup = st.text_input(_bi("الفصل / المجموعة", "Class / Group"), placeholder="KG1 - A")
        with c2:
            cbottles = st.text_input(_bi("ألوان الزجاجات (مفصولة بفاصلة)", "Bottle Colors (comma-separated)"), placeholder=_bi("أزرق، وردي", "Blue, Pink"))
            clunch = st.text_input(_bi("ألوان اللانش بوكس (مفصولة بفاصلة)", "Lunchbox Color(s) (comma-separated)"), placeholder=_bi("أخضر", "Green"))
        if st.form_submit_button("Add Child") and cname.strip():
            _latest_db = Load_db()
            _latest_db.setdefault("children", {})
            cid = f"{cname.strip()}_{len(_latest_db['children'])+1}"
            _latest_db["children"][cid] = {"name": cname.strip(), "group": cgroup.strip(), "bottle_colors": [x.strip() for x in cbottles.split(",") if x.strip()], "lunchbox_colors": [x.strip() for x in clunch.split(",") if x.strip()]}
            Save_db(_latest_db)
            st.session_state.db = _latest_db
            st.success(_bi(f"تم إضافة الطفل: {cname.strip()}", f"Added child: {cname.strip()}"))
            st.rerun()
    st.divider()
    st.markdown(_bi("### الأطفال المسجلون", "### Registered Children"))
    _mgr_db = Load_db()
    _mgr_db.setdefault("children", {})
    for cid, info in list(_mgr_db["children"].items()):
        with st.container(border=True):
            st.markdown(_bi(f"**{info.get('name', cid)}** — الفصل: `{info.get('group') or '-'}`", f"**{info.get('name', cid)}** — Class: `{info.get('group') or '-'}`"))
            ec1, ec2, ec3 = st.columns(3)
            with ec1:
                upd_name = st.text_input(_bi("اسم الطفل", "Child Name"), value=info.get("name", ""), key=f"ch_name_{cid}")
            with ec2:
                upd_grp = st.text_input(_bi("الفصل / المجموعة", "Class / Group"), value=info.get("group", ""), key=f"ch_grp_{cid}")
            with ec3:
                upd_bot = st.text_input(_bi("الزجاجات", "Bottles"), value=", ".join(info.get("bottle_colors", [])), key=f"ch_bot_{cid}")
            upd_lun = st.text_input(_bi("اللانش بوكس", "Lunchboxes"), value=", ".join(info.get("lunchbox_colors", [])), key=f"ch_lun_{cid}")
            b_save, b_del = st.columns(2)
            with b_save:
                if st.button(_bi("حفظ بيانات الطفل", "Save Child"), key=f"save_ch_{cid}"):
                    _cur_db = Load_db()
                    _cur_db.setdefault("children", {})
                    if cid in _cur_db["children"]:
                        _cur_db["children"][cid]["name"] = upd_name.strip() or info.get("name", cid)
                        _cur_db["children"][cid]["group"] = upd_grp.strip()
                        _cur_db["children"][cid]["bottle_colors"] = [x.strip() for x in upd_bot.split(",") if x.strip()]
                        _cur_db["children"][cid]["lunchbox_colors"] = [x.strip() for x in upd_lun.split(",") if x.strip()]
                        Save_db(_cur_db)
                        st.session_state.db = _cur_db
                        st.success(_bi("تم تحديث بيانات الطفل.", "Child updated."))
                        st.rerun()
            with b_del:
                if st.button(_bi("حذف الطفل", "Delete Child"), key=f"del_ch_{cid}"):
                    _cur_db = Load_db()
                    _cur_db.setdefault("children", {}).pop(cid, None)
                    Save_db(_cur_db)
                    st.session_state.db = _cur_db
                    st.success(_bi("تم حذف الطفل.", "Child deleted."))
                    st.rerun()

elif Page == "👩‍🏫 Teachers Page":
    _all_ch = st.session_state.db["children"]
    _eff_class = active_class or (session_info.get("class_group") if isinstance(session_info, dict) else "")
    if str(_role).strip().lower() in ("teacher", "assistant") and _eff_class:
        _norm = lambda s: " ".join(str(s or "").strip().lower().split())
        children = {k: v for k, v in _all_ch.items() if _norm(v.get("group")) == _norm(_eff_class)}
    else:
        children = _all_ch
    if not children:
        st.warning(_bi("يرجى إضافة طفل أولاً من صفحة إدارة الحضانة.", "Please add a child first from the Nursery Owners page."))
    else:
        cids = list(children.keys())
        sel_cid = st.selectbox(_bi("اختر الطفل", "Select Child"), cids, format_func=lambda k: f"{children[k]['name']} ({children[k].get('group','')})")
        picked = st.date_input("Report Date")
        rdate, mkey = picked.strftime("%Y-%m-%d"), picked.strftime("%Y-%m")
        is_mon, is_tue = (picked.weekday() == 0), (picked.weekday() == 1)
        al, bl, cl, ml, mhl, dr = Get_child_bundle(sel_cid)
        st.subheader(_bi("1️⃣ الأنشطة والألعاب والكتب", "1️⃣ Activities, Games & Booklets"))
        a1, a2 = st.columns(2)
        with a1:
            act_name = st.text_input(_bi("اسم النشاط أو اللعبة", "Activity / Game Name"), placeholder=_bi("تلوين / صلصال", "Painting / Play Dough"))
            act_cat = st.selectbox(_bi("تصنيف النشاط", "Activity Category"), getattr(Activitylog, "VALIDCATEGORIES", ["Art","Music","Play","Sensory","Motor","PE"]))
            act_done = st.checkbox(_bi("تم إكمال النشاط أو اللعبة", "Activity / Game Completed"), value=True)
            act_videos = st.file_uploader(_bi("رفع فيديوهات الأنشطة والألعاب", "Upload Activity / Games Videos"), type=["mp4","mov","avi","webm"], accept_multiple_files=True, key=f"act_vid_{sel_cid}_{rdate}")
            pe_name, pe_done = "", True
            if is_tue:
                pe_name = st.text_input(_bi("نشاط بدني / رياضة (الثلاثاء فقط)", "PE Activity (Tuesday only)"), placeholder=_bi("جري وتوازن", "Running & Balance"))
                pe_done = st.checkbox(_bi("تم إكمال النشاط البدني", "PE Completed"), value=True)
        with a2:
            b_type = st.text_input(_bi("نوع الكتاب / البوكلت المحلول", "Booklet Type Solved"), placeholder=_bi("صوتيات / حساب / تلوين", "Phonics / Math / Coloring"))
            b_pages = st.number_input(_bi("عدد الصفحات المحلولة", "Pages Solved"), min_value=1, value=2)
            b_done = st.checkbox(_bi("تم إكمال جزء الكتاب", "Booklet Part Completed"), value=True)
            book_photos = st.file_uploader(_bi("رفع صور كتاب الطفل", "Upload Child Booklet Photos"), type=["png","jpg","jpeg","webp"], accept_multiple_files=True, key=f"book_img_{sel_cid}_{rdate}")
            book_videos = st.file_uploader(_bi("رفع فيديوهات الكتاب", "Upload Booklet Videos"), type=["mp4","mov","avi","webm"], accept_multiple_files=True, key=f"book_vid_{sel_cid}_{rdate}")
        st.divider()
        st.subheader(_bi("2️⃣ وقت الحلقة (قرآن - عربي - إنجليزي", "2️⃣ Circle Time (Quran - Arabic - English"))
        s1, s2 = st.columns(2)
        with s1:
            q_top = st.text_input(_bi("📖 القرآن الكريم (يومي)", "📖 Quran (Daily)"), placeholder=_bi("سورة الفاتحة", "Surah Al-Fatihah"))
            q_part = st.checkbox(_bi("شارك في القرآن الكريم", "Participated in Quran"), value=True, key="t_qp")
            ar_top = st.text_input(_bi("🔤 اللغة العربية", "🔤 Arabic"), placeholder=_bi("حرف الباء", "Letter Baa"))
            ar_part = st.checkbox(_bi("شارك في اللغة العربية", "Participated in Arabic"), value=True, key="t_ap")
        with s2:
            en_top = st.text_input(_bi("🔡 اللغة الإنجليزية", "🔡 English"), placeholder="Letter B")
            en_part = st.checkbox(_bi("شارك في اللغة الإنجليزية", "Participated in English"), value=True, key="t_ep")
            fr_top, fr_part = "", True
            fr_top, fr_part = (st.text_input("🇫🇷 French (Monday only)", placeholder="Bonjour"), st.checkbox("Participated in French", value=True, key="t_fp")) if is_mon else ("", False)
        c_notes = st.text_input(_bi("ملاحظات وقت الحلقة", "Circle Time Notes"), placeholder=_bi("ملاحظات المعلمة على المشاركة أو النطق", "Teacher notes on participation or pronunciation"))
        _ct_tag_labels = {k: _bi(ar, en) for k, ar, en in CIRCLE_TIME_TAGS}
        ct_tag = st.selectbox(
            _bi("تصنيف فقرة وقت الحلقة", "Circle Time Category"),
            options=[k for k, _, _ in CIRCLE_TIME_TAGS],
            format_func=lambda k: _ct_tag_labels.get(k, k),
            key=f"circle_time_tag_{sel_cid}_{rdate}",
        )
        _ct_c1, _ct_c2 = st.columns(2)
        with _ct_c1:
            st.file_uploader(_bi("صور وقت الحلقة (Circle Time)", "Circle Time Photos"), type=["png","jpg","jpeg","webp"], accept_multiple_files=True, key=f"subj_imgs_circle_time_{sel_cid}_{rdate}")
        with _ct_c2:
            st.file_uploader(_bi("فيديوهات وقت الحلقة (Circle Time)", "Circle Time Videos"), type=["mp4","mov","webm","m4v"], accept_multiple_files=True, key=f"subj_vids_circle_time_{sel_cid}_{rdate}")
        st.divider()
        st.subheader(_bi("3️⃣ الوجبات (الإفطار، الغداء والسناك)، الأغراض وصورة إضافية", "3️⃣ Meals (Breakfast, Lunch & Snack), Items & Extra Photo"))
        st.info(_bi("ملاحظة: لا يتم تقديم حلويات أو فواكه أثناء الإفطار؛ يتم تقديمها في السناك بعد الغداء.", PARENT_FOOD_NOTE))
        m1, m2 = st.columns(2)
        with m1:
            b_cols = st.text_input(_bi("ألوان الزجاجات", "Bottle Colors"), value=", ".join(children[sel_cid].get("bottle_colors", [])))
        with m2:
            l_cols = st.text_input(_bi("ألوان اللانش بوكس", "Lunchbox Colors"), value=", ".join(children[sel_cid].get("lunchbox_colors", [])))

        meal_inputs = {}
        for p_name in ["Breakfast", "Lunch", "Snack"]:
            st.markdown(_bi(f"**🍽️ {p_name} — توزيع اللانش بوكس وطعام الحضانة**", f"**🍽️ {p_name} — Lunchbox Allocation & Nursery Food**"))
            p_choice = st.radio(
                f"{p_name} Eating Mode",
                ["Lunchbox & Nursery (Custom)", "Lunchbox only (Did not eat nursery food)", "Nursery only (Did not eat lunchbox)"],
                horizontal=True,
                key=f"mode_{p_name}"
            )
            c_hb, c_hs, c_nb, c_ns = st.columns(4)
            with c_hb:
                hb_food = st.text_input(_bi(f"أصناف لانش بوكس {p_name}", f"{p_name} Lunchbox Items"), placeholder=_bi("ما يوجد في هذه الوجبة", "What goes in this meal"), key=f"hb_{p_name}")
            with c_hs:
                default_hs = "Finished all" if p_choice != "Nursery only (Did not eat lunchbox)" else "Did not eat from lunchbox"
                hs_stat = st.text_input(_bi(f"حالة لانش بوكس {p_name}", f"{p_name} Lunchbox Status"), value=default_hs, key=f"hs_{p_name}")
            with c_nb:
                nb_food = st.text_input(_bi(f"طعام الحضانة لـ {p_name}", f"{p_name} Nursery Food"), placeholder=_bi("صنف وجبة الحضانة", "Nursery meal item"), key=f"nb_{p_name}")
            with c_ns:
                default_ns = "Ate half" if p_choice != "Lunchbox only (Did not eat nursery food)" else "Did not eat nursery food"
                ns_stat = st.text_input(_bi(f"حالة طعام الحضانة لـ {p_name}", f"{p_name} Nursery Status"), value=default_ns, key=f"ns_{p_name}")
            meal_inputs[p_name] = (p_choice, hb_food, hs_stat, nb_food, ns_stat)

        extra_photos = st.file_uploader(_bi("رفع صورة إضافية (وجبة / عامة)", "Upload Extra Photo (Meal / General)"), type=["png","jpg","jpeg","webp"], accept_multiple_files=True, key=f"extra_img_{sel_cid}_{rdate}")
        st.divider()
        st.subheader("💤 القيلولة (Nap Time)" if _is_ar else "💤 Nap Time")
        _nap_opts = ["لا", "نعم"] if _is_ar else ["No", "Yes"]
        took_nap_raw = st.radio("هل أخذ الطفل قيلولة؟" if _is_ar else "Did the child take a nap?", _nap_opts, horizontal=True, key="nap_choice")
        took_nap_yes = took_nap_raw in ("Yes", "نعم")
        nap_from, nap_to = "", ""
        if took_nap_yes:
            n1, n2 = st.columns(2)
            with n1:
                nap_from = st.text_input("وقت بداية القيلولة" if _is_ar else "Nap Start Time", placeholder="مثال: 01:00 م" if _is_ar else "e.g., 01:00 PM", key="nap_start_in")
            with n2:
                nap_to = st.text_input("وقت نهاية القيلولة" if _is_ar else "Nap End Time", placeholder="مثال: 02:30 م" if _is_ar else "e.g., 02:30 PM", key="nap_end_in")
        st.divider()
        st.subheader("🚻 التويلت (Toilet)" if _is_ar else "🚻 Toilet")
        _t_check_opts = ["لا", "نعم"] if _is_ar else ["No", "Yes"]
        used_toilet_raw = st.radio("هل تم دخول التويلت / تغيير اليوم؟" if _is_ar else "Toilet / Diaper check today?", _t_check_opts, horizontal=True, key="toilet_choice")
        used_toilet_yes = used_toilet_raw in ("Yes", "نعم")
        toilet_type, toilet_times, urine_times, stool_times = "None", 0, 0, 0
        if used_toilet_yes:
            t1, t2 = st.columns(2)
            with t1:
                _t_types = ["يورن (Urine)", "ستول (Stool)", "الاتنين (Both)"] if _is_ar else ["Urine", "Stool", "Both"]
                toilet_type = st.selectbox("النوع" if _is_ar else "Type", _t_types, key="toilet_type_sel")
            with t2:
                toilet_times = st.number_input("كم مرة؟" if _is_ar else "How many times?", min_value=1, max_value=20, value=1, step=1, key="toilet_times_num")
            if toilet_type in ("Both", "الاتنين (Both)"):
                tb1, tb2 = st.columns(2)
                with tb1:
                    urine_times = st.number_input("عدد مرات اليورن" if _is_ar else "Urine times", min_value=0, max_value=20, value=1, step=1, key="urine_times_num")
                with tb2:
                    stool_times = st.number_input("عدد مرات الستول" if _is_ar else "Stool times", min_value=0, max_value=20, value=1, step=1, key="stool_times_num")
        st.divider()
        st.subheader("4️⃣ ملاحظة وصورة خبطة أو تعويره" if _is_ar else "4️⃣ Incident / Bump Note (Separate Section)")
        bump_note = st.text_area("ملاحظة خبطة أو تعويره (إن وجدت)" if _is_ar else "Incident / Bump Note (If child got hurt or bumped)", placeholder="مثال: خبطة بسيطة في الجبهة أثناء اللعب وتم عمل كمادات." if _is_ar else "Example: Minor bump on forehead while playing; cold compress applied, child calm.")
        bump_photos = st.file_uploader("رفع صورة للخبطة أو التعويره (اختياري)" if _is_ar else "Upload Incident / Bump Photo (Optional)", type=["png","jpg","jpeg","webp"], accept_multiple_files=True, key=f"incident_bump_photo_{sel_cid}_{rdate}")
        st.divider()
        st.subheader(_bi(f"5️⃣ جديد هذا الشهر ({mkey})", f"5️⃣ New This Month ({mkey})"))
        mh1, mh2 = st.columns(2)
        with mh1:
            m_item = st.text_input(_bi("بند شهري جديد", "New Monthly Item"), placeholder=_bi("تمييز الألوان / مهارات القص", "Color recognition / Scissor skills"))
        with mh2:
            m_notes = st.text_input(_bi("ملاحظة شهرية", "Monthly Note"), placeholder=_bi("تدريب يومي داخل الفصل", "Practicing daily in class"))
        if st.button(_bi("حفظ التقرير اليومي", "Save Daily Report"), type="primary"):
            _act_vids_in = act_videos or st.session_state.get(f"act_vid_{sel_cid}_{rdate}") or []
            _book_imgs_in = book_photos or st.session_state.get(f"book_img_{sel_cid}_{rdate}") or []
            _book_vids_in = book_videos or st.session_state.get(f"book_vid_{sel_cid}_{rdate}") or []
            _extra_imgs_in = extra_photos or st.session_state.get(f"extra_img_{sel_cid}_{rdate}") or []
            _bump_imgs_in = bump_photos or st.session_state.get(f"incident_bump_photo_{sel_cid}_{rdate}") or []
            saved_act_vids = Save_uploads(_act_vids_in, f"{sel_cid}_{rdate}_act_vid")
            saved_book_imgs = Save_uploads(_book_imgs_in, f"{sel_cid}_{rdate}_book_img")
            saved_book_vids = Save_uploads(_book_vids_in, f"{sel_cid}_{rdate}_book_vid")
            saved_extra_imgs = Save_uploads(_extra_imgs_in, f"{sel_cid}_{rdate}_extra_img")
            saved_bump_imgs = Save_uploads(_bump_imgs_in, f"{sel_cid}_{rdate}_bump_img")
            if act_name.strip():
                al.Addactivity(rdate, act_name.strip(), act_cat)
                al.Setstatus(rdate, act_name.strip(), act_done)
                for vp in saved_act_vids:
                    al.Addphoto(rdate, act_name.strip(), vp)
            if is_tue and pe_name.strip():
                al.Addactivity(rdate, pe_name.strip(), "PE")
                al.Setstatus(rdate, pe_name.strip(), pe_done)
            if b_type.strip():
                bl.Addbooklet(rdate, b_type.strip(), pages=int(b_pages), completed=b_done)
            sessions_to_add = [("Quran", q_top, q_part), ("Arabic", ar_top, ar_part), ("English", en_top, en_part)] + ([("French", fr_top, fr_part)] if is_mon else [])
            for subj, top, part in sessions_to_add:
                if top.strip():
                    try:
                        cl.Addsession(rdate, top.strip(), part, None if part else "Did not participate", c_notes.strip(), Subject=subj)
                    except TypeError:
                        cl.Addsession(rdate, top.strip(), part, None if part else "Did not participate", c_notes.strip())
            ml.Setitemsinfo(Bottlecolors=[x.strip() for x in b_cols.split(",") if x.strip()] or None, Lunchboxcolor=[x.strip() for x in l_cols.split(",") if x.strip()] or None)
            for p_name, (p_choice, hb_food, hs_stat, nb_food, ns_stat) in meal_inputs.items():
                if p_choice == "Nursery only (Did not eat lunchbox)":
                    if hb_food.strip():
                        ml.Addmealentry(rdate, p_name, "Home", hb_food.strip(), "Did not eat from lunchbox")
                    if nb_food.strip():
                        ml.Addmealentry(rdate, p_name, "Nursery", nb_food.strip(), ns_stat.strip() or "Ate")
                elif p_choice == "Lunchbox only (Did not eat nursery food)":
                    if hb_food.strip():
                        ml.Addmealentry(rdate, p_name, "Home", hb_food.strip(), hs_stat.strip() or "Ate")
                    if nb_food.strip():
                        ml.Addmealentry(rdate, p_name, "Nursery", nb_food.strip(), "Did not eat nursery food")
                else:
                    if hb_food.strip():
                        ml.Addmealentry(rdate, p_name, "Home", hb_food.strip(), hs_stat.strip())
                    if nb_food.strip():
                        ml.Addmealentry(rdate, p_name, "Nursery", nb_food.strip(), ns_stat.strip())
            if m_item.strip():
                mhl.Addhighlight(mkey, m_item.strip(), m_notes.strip())
            buf = io.StringIO()
            with redirect_stdout(buf):
                dr.Showbydate(rdate)
            rep_final = buf.getvalue()
            if _is_ar:
                if took_nap_yes:
                    time_range = f" (من {nap_from.strip()} إلى {nap_to.strip()})" if (nap_from.strip() or nap_to.strip()) else ""
                    rep_final += f"\n[القيلولة]\n- أخذ قيلولة: نعم{time_range}\n"
                else:
                    rep_final += "\n[القيلولة]\n- أخذ قيلولة: لا\n"
                if used_toilet_yes:
                    if toilet_type in ("Both", "الاتنين (Both)"):
                        total_t = int(urine_times) + int(stool_times)
                        rep_final += f"\n[التويلت]\n- دخول التويلت: نعم (الاتنين — الإجمالي {total_t} مرات: يورن {int(urine_times)}، ستول {int(stool_times)})\n"
                    else:
                        rep_final += f"\n[التويلت]\n- دخول التويلت: نعم ({toilet_type} — {int(toilet_times)} مرة)\n"
                else:
                    rep_final += "\n[التويلت]\n- دخول التويلت: لا\n"
                if bump_note.strip():
                    rep_final += f"\n[ملاحظة خبطة أو تعويره]\n- {bump_note.strip()}\n"
            else:
                if took_nap_yes:
                    time_range = f" ({nap_from.strip()} - {nap_to.strip()})" if (nap_from.strip() or nap_to.strip()) else ""
                    rep_final += f"\n[Nap Time]\n- Took a nap: Yes{time_range}\n"
                else:
                    rep_final += "\n[Nap Time]\n- Took a nap: No\n"
                if used_toilet_yes:
                    if toilet_type in ("Both", "الاتنين (Both)"):
                        total_t = int(urine_times) + int(stool_times)
                        rep_final += f"\n[Toilet]\n- Used toilet: Yes (Both — {total_t} times total: Urine {int(urine_times)}, Stool {int(stool_times)})\n"
                    else:
                        rep_final += f"\n[Toilet]\n- Used toilet: Yes ({toilet_type} — {int(toilet_times)} times)\n"
                else:
                    rep_final += "\n[Toilet]\n- Used toilet: No\n"
                if bump_note.strip():
                    rep_final += f"\n[Incident / Bump Note]\n- {bump_note.strip()}\n"
            _latest_db = Load_db()
            _latest_db.setdefault("reports", {}).setdefault(sel_cid, {})[rdate] = rep_final
            _prev_m = _latest_db.get("media", {}).get(sel_cid, {}).get(rdate, {})
            _base_m = {"booklet_photos": saved_book_imgs, "activity_videos": saved_act_vids, "booklet_videos": saved_book_vids, "extra_photos": saved_extra_imgs, "bump_photos": saved_bump_imgs}
            _subj_u = {k: (st.session_state.get(f"subj_imgs_{k}_{sel_cid}_{rdate}", []), st.session_state.get(f"subj_vids_{k}_{sel_cid}_{rdate}", [])) for k, _, _ in SUBJECT_MEDIA_SPECS}
            _cid_k, _rdate_k = str(sel_cid), str(rdate)
            _merged_m = merge_subject_media(_prev_m, _base_m, _subj_u, Save_uploads, _cid_k, _rdate_k)
            _media_root = _latest_db.setdefault("media", {})
            _media_root.setdefault(_cid_k, {})[_rdate_k] = _merged_m
            Save_db(_latest_db)
            try:
                _reloaded = Load_db()
                if isinstance(_reloaded, dict) and _reloaded.get("media"):
                    _reloaded.setdefault("media", {}).setdefault(_cid_k, {})[_rdate_k] = _merged_m
                    st.session_state.db = _reloaded
                else:
                    st.session_state.db = _latest_db
            except Exception:
                st.session_state.db = _latest_db
            st.success(_bi("تم حفظ التقرير اليومي والملاحظات والوسائط بنجاح!", "Daily report, notes & media saved successfully!"))
            st.rerun()


def _media_urls(items):
    out = []
    seen = set()
    for item in items or []:
        if isinstance(item, dict):
            val = item.get("url") or item.get("path") or ""
        else:
            val = item
        s = str(val).strip() if val is not None else ""
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out

def _media_name(val, fallback="media"):
    s = str(val or "").strip()
    if not s:
        return fallback
    clean = s.split("?", 1)[0].rstrip("/")
    return Path(clean).name or fallback

def _is_url(val):
    if not isinstance(val, str):
        return False
    s = val.strip().lower()
    return s.startswith(("http://", "https://", "data:image/"))

def _safe_show_image(path_or_url, caption):
    if not path_or_url:
        return
    if isinstance(path_or_url, str) and path_or_url.strip().lower().startswith("data:image/"):
        try:
            import base64
            _, b64_part = path_or_url.split(",", 1)
            st.image(base64.b64decode(b64_part), caption=caption)
            return
        except Exception:
            st.warning(_bi("تعذر عرض الصورة حالياً.", "Unable to display image right now."))
            return
    if isinstance(path_or_url, str) and path_or_url.startswith("file://"):
        path_or_url = path_or_url[7:]
    _cand_path = path_or_url
    if isinstance(path_or_url, str) and not _is_url(path_or_url) and not os.path.exists(path_or_url):
        _alt = Path(MEDIA_DIR) / Path(path_or_url).name
        if _alt.exists():
            _cand_path = str(_alt)
    if _is_url(path_or_url) or os.path.exists(_cand_path):
        path_or_url = _cand_path
        try:
            st.image(path_or_url, caption=caption)
        except Exception:
            st.warning(_bi("تعذر عرض الصورة حالياً.", "Unable to display image right now."))
    else:
        st.info(_bi(f"الصورة غير متوفرة حالياً ({Path(str(path_or_url)).name}).", f"Image not available right now ({Path(str(path_or_url)).name})."))

def _safe_show_video(path_or_url):
    if not path_or_url:
        return
    if _is_url(path_or_url) or os.path.exists(path_or_url):
        try:
            st.video(path_or_url)
        except Exception as e:
            st.warning(_bi("تعذر تشغيل الفيديو حالياً.", "Unable to play video right now."))
            if _is_url(path_or_url):
                st.markdown(f"[{_bi('فتح الفيديو مباشرة', 'Open video directly')}]({path_or_url})")
            st.caption(str(e)[:120])
    else:
        st.info(_bi("الفيديو غير متوفر حالياً.", "Video is not available right now."))

if Page == "👨‍👩‍👧 Parents Page" and str(_role).strip().lower() in ("parent", "owner", "admin"):
    if str(_role).strip().lower() in ("teacher", "assistant"):
        st.info(_bi("لتعديل اليومية والتقارير، يرجى الانتقال إلى صفحة المعلمين (Teachers Page).", "To edit diaries and reports, please use the Teachers Page."))
    fresh_db = Load_db()
    fresh_db.setdefault("children", {})
    fresh_db.setdefault("reports", {})
    fresh_db.setdefault("media", {})
    st.session_state.db = fresh_db

    _pch = fresh_db["children"]
    _role_l = str(_role).strip().lower()
    if _role_l in ("owner", "admin"):
        children = _pch
    else:
        _linked_raw = session_info.get("linked_children") or session_info.get("child_ids") or session_info.get("children") or []
        if isinstance(_linked_raw, str):
            _linked_ids = {x.strip() for x in _linked_raw.split(",") if x.strip()}
        elif isinstance(_linked_raw, (list, tuple, set)):
            _linked_ids = {str(x).strip() for x in _linked_raw if str(x).strip()}
        else:
            _linked_ids = set()

        _matched = {k: v for k, v in _pch.items() if str(k).strip() in _linked_ids or str(v.get("id", "")).strip() in _linked_ids}
        if not _matched:
            _ac = str(session_info.get("child_name") or session_info.get("username", "")).replace("_", " ").strip().lower()
            if _ac and _ac not in ("parent", "user", "admin", "owner"):
                _matched = {
                    k: v for k, v in _pch.items()
                    if _ac in str(v.get("name", "")).strip().lower()
                    or str(v.get("name", "")).strip().lower() in _ac
                    or _ac in str(v.get("parent_username", "")).strip().lower()
                    or _ac in str(v.get("parent_name", "")).strip().lower()
                }
        children = _matched or _pch
    sel_cid = None
    if not children:
        st.info(_bi("لا يوجد أطفال مسجلون حتى الآن.", "No children registered yet."))
    else:
        cids = list(children.keys())
        sel_cid = cids[0] if len(cids) == 1 else st.selectbox(
            "Select Child",
            cids,
            format_func=lambda k: f"{children[k].get('name', '')} ({children[k].get('group', '')})"
        )

    if sel_cid:
        picked = st.date_input("Select Report Date")
        rdate = picked.strftime("%Y-%m-%d")
        st.info(_bi("ملاحظة: لا يتم تقديم حلويات أو فواكه أثناء الإفطار؛ يتم تقديمها في السناك بعد الغداء.", PARENT_FOOD_NOTE))

        reports_map = fresh_db.get("reports", {}) or {}
        media_map = fresh_db.get("media", {}) or {}

        def _lookup_child_bucket(bucket, cid):
            if not isinstance(bucket, dict):
                return {}
            if cid in bucket and isinstance(bucket[cid], dict):
                return bucket[cid]
            target = str(cid).strip().lower()
            for k, v in bucket.items():
                if str(k).strip().lower() == target and isinstance(v, dict):
                    return v
            return {}

        child_reports = _lookup_child_bucket(reports_map, sel_cid)
        child_media = _lookup_child_bucket(media_map, sel_cid)

        selected_rdate = rdate
        rep_text = child_reports.get(rdate)
        if not rep_text and child_reports:
            latest_date = sorted(child_reports.keys())[-1]
            st.warning(_bi(f"لا يوجد تقرير لتاريخ {rdate}. يتم عرض أحدث تقرير محفوظ لهذا الطفل ({latest_date}):", f"No report for {rdate}. Showing latest saved report for this child ({latest_date}):"))
            rep_text = child_reports[latest_date]
            rdate = latest_date

        media_info = child_media.get(selected_rdate) or child_media.get(rdate) or {}
        if not media_info and isinstance(child_media, dict) and child_media:
            _fallback_date = sorted(child_media.keys())[-1]
            _cand = child_media.get(_fallback_date) or {}
            if any(v for v in _cand.values() if v):
                media_info = _cand
                st.caption(_bi(f"عرض وسائط آخر تاريخ متاح ({_fallback_date})", f"Showing media from latest available date ({_fallback_date})"))
        if not rep_text:
            st.info(_bi(
                f"لا يوجد تقرير محفوظ للطفل {sel_cid} بتاريخ {rdate}.",
                f"No daily report saved for {sel_cid} on {rdate}."
            ))
        else:
            _mm_cid = sel_cid
            _mm_cname = children[sel_cid].get("name", sel_cid)
            # === MISS_MAMY_PARENTS_HOOK ===
            # === MISS_MAMY_PARENTS_HUB_HOOK ===
            # === MISS_MAMY_EXPORT_HOOK ===
            if "Render_daily_diary_export" in globals():
                Render_daily_diary_export(_mm_cid, _mm_cname)
            if "Render_kid_avatar_and_hero" in globals():
                Render_kid_avatar_and_hero(_mm_cid, _mm_cname)
            if "Render_active_nav_mini_game" in globals():
                Render_active_nav_mini_game(_mm_cid, _mm_cname)
            if "Render_journey_and_play_strip" in globals():
                Render_journey_and_play_strip(_mm_cid, _mm_cname)

            _mm_render_parent_daily_report(
                _mm_cid,
                _mm_cname,
                rdate,
                rep_text,
                media_info=media_info,
                show_card=True,
            )
            for p_vid in _media_urls(list(media_info.get("activity_videos", [])) + list(media_info.get("booklet_videos", []))):
                _safe_show_video(p_vid)
            for _k, _ar, _en in SUBJECT_MEDIA_SPECS:
                if _k == "circle_time":
                    continue
                _imgs = _media_urls(media_info.get(f"{_k}_photos", []))
                _vids = _media_urls(media_info.get(f"{_k}_videos", []))
                if _imgs or _vids:
                    st.markdown(f"**{_ar} / {_en}**")
                    for _ip in _imgs:
                        _safe_show_image(_ip, f"{_en} — {_media_name(_ip)}")
                    for _vp in _vids:
                        _safe_show_video(_vp)
            _ct_media = media_info.get("circle_time_media", {}) if isinstance(media_info.get("circle_time_media", {}), dict) else {}
            _ct_photos = list(_ct_media.get("photos", []) or [])
            _ct_videos = list(_ct_media.get("videos", []) or [])
            _seen_ct_p = {normalize_media_item(x).get("url") for x in _ct_photos if normalize_media_item(x).get("url")}
            _seen_ct_v = {normalize_media_item(x).get("url") for x in _ct_videos if normalize_media_item(x).get("url")}
            for _legacy_p in media_info.get("circle_time_photos", []) or []:
                _np = normalize_media_item(_legacy_p, default_tag="general")
                if _np.get("url") and _np["url"] not in _seen_ct_p:
                    _ct_photos.append(_np)
                    _seen_ct_p.add(_np["url"])
            for _legacy_v in media_info.get("circle_time_videos", []) or []:
                _nv = normalize_media_item(_legacy_v, default_tag="general")
                if _nv.get("url") and _nv["url"] not in _seen_ct_v:
                    _ct_videos.append(_nv)
                    _seen_ct_v.add(_nv["url"])
            if _ct_photos or _ct_videos:
                st.markdown(_bi("**وقت الحلقة / Circle Time**", "**Circle Time**"))
                for _cp in _ct_photos:
                    _url = normalize_media_item(_cp).get("url") or _cp
                    _safe_show_image(_url, f"Circle Time — {_media_name(_url)}")
                for _cv in _ct_videos:
                    _url = normalize_media_item(_cv).get("url") or _cv
                    _safe_show_video(_url)



# === MISS_MAMY_NEW_CHILDREN_REQUESTS_PAGE ===




def _mm_render_class_event_uploader(role: str, active_class: str = ""):
    import uuid, datetime as _dt
    role_norm = str(role or "").strip().lower()
    if role_norm not in ("owner", "admin", "teacher", "teachers", "staff"):
        return

    db_cur = st.session_state.get("db")
    if not isinstance(db_cur, dict):
        db_cur = Load_db()
        st.session_state.db = db_cur
    events = db_cur.setdefault("events_gallery", [])
    if not isinstance(events, list):
        events = []
        db_cur["events_gallery"] = events

    st.subheader(_bi("🎉 صور الكلاس في الحفلات والإيفنتات", "🎉 Class Photos in Events & Parties"))
    event_titles = [e.get("title", "Event") for e in events if isinstance(e, dict) and e.get("title")]

    with st.expander(_bi("➕ إضافة صور كلاسك لإيفنت (أو إنشاء إيفنت جديد)", "➕ Add Your Class Photos to an Event"), expanded=False):
        with st.form(f"mm_class_ev_form_{active_class or 'all'}", clear_on_submit=True):
            mode = st.radio(
                _bi("الاختيار", "Choice"),
                [_bi("إضافة صور لإيفنت موجود", "Add to existing event"), _bi("إنشاء إيفنت جديد بصور الكلاس", "Create new event with class photos")],
                horizontal=True,
            )
            sel_ev = st.selectbox(_bi("اختر الإيفنت", "Select Event"), event_titles or [_bi("حفلة المدرسة", "School Event")])
            new_title = st.text_input(_bi("اسم الإيفنت الجديد", "New Event Title"))
            cls_name = st.text_input(_bi("اسم الكلاس", "Class Name"), value=str(active_class or ""))
            ev_date = st.date_input(_bi("التاريخ", "Date"), value=_dt.date.today())
            ev_note = st.text_input(_bi("ملاحظة قصيرة", "Short Note"))
            ev_files = st.file_uploader(
                _bi("ارفع صور الكلاس", "Upload Class Photos"),
                type=["png", "jpg", "jpeg", "webp"],
                accept_multiple_files=True,
            )
            ok = st.form_submit_button(_bi("💾 حفظ صور الكلاس", "💾 Save Class Photos"), type="primary")
            if ok:
                saved_imgs = Save_uploads(ev_files, f"class_ev_{(cls_name or 'all').replace(' ', '_')}") if ev_files else []
                latest_db = Load_db()
                if not isinstance(latest_db, dict):
                    latest_db = dict(db_cur)
                ev_list = latest_db.setdefault("events_gallery", [])
                if not isinstance(ev_list, list):
                    ev_list = []
                    latest_db["events_gallery"] = ev_list

                target_title = new_title.strip() if "إنشاء" in mode or "Create" in mode else sel_ev
                target_ev = next(
                    (x for x in ev_list if isinstance(x, dict) and str(x.get("title")) == str(target_title) and "إنشاء" not in mode and "Create" not in mode),
                    None,
                )
                cls_key = (cls_name or active_class or "General").strip()
                if target_ev is not None:
                    by_cls = target_ev.setdefault("class_photos", {})
                    if not isinstance(by_cls, dict):
                        by_cls = {}
                        target_ev["class_photos"] = by_cls
                    by_cls.setdefault(cls_key, []).extend(saved_imgs)
                    target_ev.setdefault("photos", []).extend(saved_imgs)
                else:
                    ev_list.insert(0, {
                        "id": uuid.uuid4().hex[:10],
                        "title": target_title or "School Event",
                        "category": "School Event",
                        "date": ev_date.isoformat(),
                        "note": ev_note.strip(),
                        "photos": list(saved_imgs),
                        "class_photos": {cls_key: list(saved_imgs)},
                        "created_by": role_norm,
                    })
                Save_db(latest_db)
                st.session_state.db = latest_db
                st.success(_bi("تم حفظ صور الكلاس وظهورها للأهالي!", "Class photos saved and shared with parents!"))
                st.rerun()


def _mm_render_parent_events_feed(child_class: str = ""):
    db_cur = st.session_state.get("db") or {}
    events = db_cur.get("events_gallery")
    if not isinstance(events, list):
        try:
            _fdb = Load_db()
            if isinstance(_fdb, dict) and isinstance(_fdb.get("events_gallery"), list):
                events = _fdb["events_gallery"]
                db_cur["events_gallery"] = events
        except Exception:
            events = []
    if not isinstance(events, list) or not events:
        return

    st.markdown("### 🎉 " + _bi("أحدث الحفلات والإيفنتات (صور الكلاس والمدرسة)", "Latest Events & Parties (Class & School Photos)"))
    for ev in events[:5]:
        if not isinstance(ev, dict):
            continue
        title = str(ev.get("title", "Event"))
        ev_date = str(ev.get("date", ""))
        note = str(ev.get("note", ""))
        by_cls = ev.get("class_photos") if isinstance(ev.get("class_photos"), dict) else {}
        cls_imgs = []
        if child_class:
            for k, v in by_cls.items():
                if str(k).strip().lower() == str(child_class).strip().lower():
                    cls_imgs.extend(v or [])
        imgs = _media_urls(cls_imgs or ev.get("photos", []))

        with st.container(border=True):
            st.markdown(f"**{title}** • `{ev_date}`" + (f" — {_bi('كلاس', 'Class')}: `{child_class}`" if cls_imgs and child_class else ""))
            if note:
                st.caption(note)
            if imgs:
                cols = st.columns(min(3, len(imgs)))
                for i, u in enumerate(imgs[:6]):
                    with cols[i % len(cols)]:
                        _safe_show_image(u, f"{title} ({i+1})")

def _mm_render_events_and_parties(role: str):
    import uuid
    import datetime as _dt

    role_norm = str(role or "").strip().lower()
    can_manage = role_norm in ("owner", "admin", "teacher", "teachers", "staff")

    st.markdown(
        """
        <style>
          .mm-event-card {
            background: linear-gradient(145deg, #fff9fc 0%, #f3f9ff 100%);
            border: 2px solid rgba(43, 138, 198, 0.22);
            border-radius: 20px;
            padding: 16px 18px;
            margin-bottom: 14px;
            box-shadow: 0 8px 20px rgba(23, 63, 99, 0.06);
          }
          .mm-event-tag {
            display: inline-block;
            background: linear-gradient(135deg, #EA5B9B, #F58220);
            color: #fff;
            font-weight: 700;
            font-size: 12px;
            padding: 3px 10px;
            border-radius: 999px;
            margin-bottom: 6px;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.header(_bi("🎉 صور الحفلات والإيفنتات", "🎉 Events & Parties Gallery"))
    st.caption(_bi(
        "ألبومات صور الحفلات، أعياد الميلاد، والأنشطة الخاصة بأكاديمية Miss Mamy British.",
        "Photo albums for parties, birthdays, and special events at Miss Mamy British Academy."
    ))

    db_cur = st.session_state.get("db")
    if not isinstance(db_cur, dict):
        db_cur = Load_db()
        st.session_state.db = db_cur
    events = db_cur.setdefault("events_gallery", [])
    if not isinstance(events, list):
        events = []
        db_cur["events_gallery"] = events

    if can_manage:
        with st.expander(_bi("➕ إضافة حفلة أو إيفنت جديد", "➕ Add New Party / Event"), expanded=len(events) == 0):
            with st.form("mm_add_event_form", clear_on_submit=True):
                c1, c2, c3 = st.columns([2, 1, 1])
                with c1:
                    ev_title = st.text_input(_bi("اسم الحفلة / الإيفنت", "Event / Party Title"), placeholder=_bi("مثال: حفلة الكريسماس", "e.g. Winter Party"))
                with c2:
                    ev_type = st.selectbox(
                        _bi("التصنيف", "Category"),
                        ["Birthday Party", "Seasonal Party", "Graduation", "Field Trip", "School Event"],
                    )
                with c3:
                    ev_date = st.date_input(_bi("التاريخ", "Date"), value=_dt.date.today())

                ev_note = st.text_area(_bi("وصف قصير (اختياري)", "Short Note (Optional)"))
                ev_files = st.file_uploader(
                    _bi("رفع صور الحفلة أو الإيفنت", "Upload Event / Party Photos"),
                    type=["png", "jpg", "jpeg", "webp"],
                    accept_multiple_files=True,
                )
                submitted = st.form_submit_button(_bi("💾 حفظ الألبوم", "💾 Save Album"), type="primary")

                if submitted:
                    if not ev_title.strip():
                        st.warning(_bi("من فضلك أدخلي اسم الحفلة أو الإيفنت.", "Please enter an event title."))
                    else:
                        saved_imgs = Save_uploads(ev_files, f"event_{ev_date.isoformat()}") if ev_files else []
                        latest_db = Load_db()
                        if not isinstance(latest_db, dict):
                            latest_db = dict(db_cur)
                        ev_list = latest_db.setdefault("events_gallery", [])
                        if not isinstance(ev_list, list):
                            ev_list = []
                            latest_db["events_gallery"] = ev_list
                        ev_list.insert(0, {
                            "id": uuid.uuid4().hex[:10],
                            "title": ev_title.strip(),
                            "category": ev_type,
                            "date": ev_date.isoformat(),
                            "note": ev_note.strip(),
                            "photos": saved_imgs,
                            "created_by": role_norm,
                        })
                        Save_db(latest_db)
                        st.session_state.db = latest_db
                        st.success(_bi("تم حفظ ألبوم الحفلة بنجاح!", "Event album saved successfully!"))
                        st.rerun()

    if not events:
        st.info(_bi("لا توجد حفلات أو إيفنتات مضافة حتى الآن.", "No parties or events have been added yet."))
        return

    f_col1, f_col2 = st.columns([2, 1])
    with f_col1:
        search_q = st.text_input(_bi("بحث باسم الحفلة", "Search by event name"), placeholder="...").strip().lower()
    with f_col2:
        cats = ["All"] + sorted({str(e.get("category") or "School Event") for e in events if isinstance(e, dict)})
        sel_cat = st.selectbox(_bi("تصفية بالتصنيف", "Filter by category"), cats)

    filtered = [
        e for e in events
        if isinstance(e, dict)
        and (sel_cat == "All" or str(e.get("category") or "School Event") == sel_cat)
        and (not search_q or search_q in str(e.get("title", "")).lower() or search_q in str(e.get("note", "")).lower())
    ]

    if not filtered:
        st.info(_bi("لا توجد نتائج مطابقة للبحث.", "No matching events found."))
        return

    for ev in filtered:
        ev_id = str(ev.get("id", ""))
        title = str(ev.get("title", "Event"))
        cat = str(ev.get("category", "School Event"))
        ev_date = str(ev.get("date", ""))
        note = str(ev.get("note", ""))
        photos = _media_urls(ev.get("photos", []))

        st.markdown(
            f"""
            <div class="mm-event-card">
              <div class="mm-event-tag">{cat} • {ev_date}</div>
              <h4 style="margin:2px 0 6px 0;">{title}</h4>
              <div style="opacity:0.85;">{note}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if photos:
            cols = st.columns(min(3, len(photos)))
            for idx, p_url in enumerate(photos):
                with cols[idx % len(cols)]:
                    _safe_show_image(p_url, f"{title} ({idx + 1})")
        else:
            st.caption(_bi("لا توجد صور مرفقة لهذا الألبوم.", "No photos attached to this album."))

        if can_manage and ev_id:
            if st.button(_bi("🗑️ حذف الألبوم", "🗑️ Delete Album"), key=f"del_ev_{ev_id}"):
                latest_db = Load_db()
                ev_list = latest_db.get("events_gallery", [])
                if isinstance(ev_list, list):
                    latest_db["events_gallery"] = [x for x in ev_list if not (isinstance(x, dict) and str(x.get("id")) == ev_id)]
                    Save_db(latest_db)
                    st.session_state.db = latest_db
                    st.rerun()



if Page == "🎉 Events & Parties":
    _mm_render_events_and_parties(_role)

if Page == "🆕 New Children Requests":
    if str(_role).strip().lower() != "owner":
        st.error(_bi("هذه الصفحة متاحة لصاحبة الحضانة فقط.", "This page is available for Nursery Owners only."))
    else:
        st.subheader(_bi("🆕 طلبات تسجيل الأطفال الجديدة", "🆕 New Children Requests"))

        _db = st.session_state.get("db", {}) if isinstance(st.session_state.get("db"), dict) else {}
        _reqs = []
        for _key in ("new_children_requests", "pending_children", "admission_requests", "child_requests"):
            _val = st.session_state.get(_key) or _db.get(_key)
            if isinstance(_val, list) and _val:
                _reqs = _val
                break
            if isinstance(_val, dict) and _val:
                _reqs = [dict(v, id=k) if isinstance(v, dict) else {"id": k, "value": v} for k, v in _val.items()]
                break

        if not _reqs:
            st.info(
                _bi(
                    "لا توجد طلبات تسجيل أطفال جديدة حالياً.",
                    "No new children requests at the moment."
                )
            )
        else:
            for _idx, _req in enumerate(_reqs):
                with st.container(border=True):
                    _name = _req.get("child_name") or _req.get("name") or _req.get("id") or f"Request #{_idx + 1}"
                    _parent = _req.get("parent_name") or _req.get("parent_username") or "-"
                    _age = _req.get("age") or _req.get("dob") or "-"
                    _status = _req.get("status") or "pending"
                    st.markdown(f"**{_name}** — {_bi('ولي الأمر', 'Parent')}: {_parent} | {_bi('العمر', 'Age')}: {_age} | `{_status}`")
