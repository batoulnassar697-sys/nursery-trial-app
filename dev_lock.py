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
    expected_user = _get_secret("DEV_USERNAME", "")
    salt = _get_secret("DEV_AUTH_SALT", "")
    expected_hash = _get_secret("DEV_AUTH_HASH", "")

    if not expected_user or not salt or not expected_hash:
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


def set_app_locked(locked: bool, updated_by: str = "admin") -> None:
    LOCK_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOCK_STATE_FILE.write_text(
        json.dumps({"locked": bool(locked), "updated_by": updated_by}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def is_developer_authenticated() -> bool:
    return bool(st.session_state.get("dev_authenticated", False))


def render_developer_access_section(location=None) -> None:
    # Removed Developer Access UI so login uses standard user/password accounts in auth_access.py
    return None


def enforce_app_lock_or_stop() -> None:
    if is_developer_authenticated():
        return

    if is_app_locked():
        st.markdown("### 🔒 التطبيق مغلق حالياً")
        st.info("هذا التطبيق مغلق حالياً ولا يمكن استخدامه في الوقت الحالي.")
        st.stop()
