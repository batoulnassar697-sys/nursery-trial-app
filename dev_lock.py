import hashlib
import hmac
import json
import os
from pathlib import Path
import streamlit as st

LOCK_STATE_FILE = Path(__file__).resolve().parent / "data" / "app_lock_state.json"


def _get_secret(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.getenv(key, default).strip()


def verify_developer_credentials(username: str, password: str) -> bool:
    expected_user = _get_secret("DEV_USERNAME", "mariam_dev")
    salt = _get_secret("DEV_AUTH_SALT", "")
    expected_hash = _get_secret("DEV_AUTH_HASH", "")

    if not salt or not expected_hash:
        return False

    user_ok = hmac.compare_digest(
        (username or "").strip().encode("utf-8"),
        expected_user.encode("utf-8"),
    )
    computed_hash = hashlib.pbkdf2_hmac(
        "sha256",
        (password or "").encode("utf-8"),
        salt.encode("utf-8"),
        200_000,
    ).hex()
    pass_ok = hmac.compare_digest(computed_hash.encode("utf-8"), expected_hash.encode("utf-8"))
    return user_ok and pass_ok


def is_app_locked() -> bool:
    if not LOCK_STATE_FILE.exists():
        return False
    try:
        data = json.loads(LOCK_STATE_FILE.read_text(encoding="utf-8"))
        return bool(data.get("locked", False))
    except Exception:
        return False


def set_app_locked(locked: bool, updated_by: str = "developer") -> None:
    LOCK_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOCK_STATE_FILE.write_text(
        json.dumps({"locked": bool(locked), "updated_by": updated_by}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def is_developer_authenticated() -> bool:
    return bool(st.session_state.get("dev_authenticated", False))


def render_developer_access_section(location=None) -> None:
    """
    Allows the developer to sign in anytime (only for developer credentials)
    and shows full app lock/unlock controls once authenticated as developer.
    """
    container = location if location is not None else st.sidebar
    locked_now = is_app_locked()
    dev_user_configured = _get_secret("DEV_USERNAME", "mariam_dev")

    with container:
        if is_developer_authenticated():
            st.markdown("---")
            st.caption("Developer Controls")
            if locked_now:
                st.warning("التطبيق مقفول حالياً على المستخدمين.")
                if st.button("🔓 فتح التطبيق للجميع", key="dev_unlock_app_btn", use_container_width=True):
                    set_app_locked(False, updated_by=dev_user_configured)
                    st.rerun()
            else:
                st.success("التطبيق مفتوح للجميع.")
                if st.button("🔒 قفل التطبيق بالكامل", key="dev_lock_app_btn", use_container_width=True):
                    set_app_locked(True, updated_by=dev_user_configured)
                    st.rerun()

            if st.button("خروج من حساب المطور", key="dev_logout_btn", use_container_width=True):
                st.session_state["dev_authenticated"] = False
                st.rerun()
        else:
            with st.expander("Developer Access", expanded=False):
                with st.form("dev_sidebar_login_form", clear_on_submit=True):
                    u_input = st.text_input("Developer Username", key="dev_u_input")
                    p_input = st.text_input("Developer Password", type="password", key="dev_p_input")
                    go_btn = st.form_submit_button("دخول المطور", use_container_width=True)
                    if go_btn:
                        if verify_developer_credentials(u_input, p_input):
                            st.session_state["dev_authenticated"] = True
                            st.success("تم تسجيل دخول المطور.")
                            st.rerun()
                        else:
                            st.error("بيانات الدخول غير صحيحة.")


def enforce_app_lock_or_stop() -> None:
    """
    Always renders developer access in sidebar so the developer can log in and lock/unlock.
    If the app is locked and the current session is not the developer, stops the app.
    """
    render_developer_access_section(st.sidebar)

    if is_developer_authenticated():
        return

    if is_app_locked():
        st.markdown("### 🔒 التطبيق مغلق حالياً")
        st.info("هذا التطبيق مغلق حالياً بواسطة المطور ولا يمكن استخدامه في الوقت الحالي.")
        with st.form("developer_unlock_form", clear_on_submit=True):
            dev_user = st.text_input("اسم مستخدم المطور (Developer Username)")
            dev_pass = st.text_input("كلمة مرور المطور (Developer Password)", type="password")
            submitted = st.form_submit_button("دخول المطور وفتح التطبيق")
            if submitted:
                if verify_developer_credentials(dev_user, dev_pass):
                    st.session_state["dev_authenticated"] = True
                    st.success("تم التحقق من حساب المطور بنجاح.")
                    st.rerun()
                else:
                    st.error("بيانات المطور غير صحيحة.")
        st.stop()
