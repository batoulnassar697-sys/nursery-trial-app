import hashlib, json
from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
ACCESS_FILE = BASE_DIR / "access_config.json"
APPS_FILE = BASE_DIR / "applications.json"
ROLE_LABELS = {"owner": "Owner", "teacher": "Teacher", "parent": "Parent", "apply": "Apply"}

def _hash_password(password: str) -> str:
    return hashlib.sha256((password or "").strip().encode("utf-8")).hexdigest()

def _build_default_config() -> dict:
    return {
        "classes": ["Class A", "Class B", "Baby Class"],
        "users": {
            "owner": {"name": "Owner", "password_hash": _hash_password("123"), "role": "owner", "classes": ["Class A", "Class B", "Baby Class"], "child_name": ""},
            "teacher_a1": {"name": "Teacher A1", "password_hash": _hash_password("111"), "role": "teacher", "classes": ["Class A"], "child_name": ""},
            "teacher_a2": {"name": "Teacher A2", "password_hash": _hash_password("1234"), "role": "teacher", "classes": ["Class A"], "child_name": ""},
            "teacher_b1": {"name": "Teacher B1", "password_hash": _hash_password("1234"), "role": "teacher", "classes": ["Class B"], "child_name": ""},
            "parent_1": {"name": "Parent Omar", "password_hash": _hash_password("222"), "role": "parent", "classes": ["Class A"], "child_name": "Omar"},
        },
    }

def load_access_config() -> dict:
    cfg = _build_default_config()
    if ACCESS_FILE.exists():
        try:
            d = json.loads(ACCESS_FILE.read_text(encoding="utf-8"))
            if isinstance(d, dict) and "users" in d and "classes" in d:
                return d
        except Exception:
            pass
    ACCESS_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg

def save_access_config(config: dict) -> None:
    ACCESS_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

def load_applications() -> list:
    if APPS_FILE.exists():
        try:
            d = json.loads(APPS_FILE.read_text(encoding="utf-8"))
            if isinstance(d, list):
                return d
        except Exception:
            pass
    return []

def save_application(entry: dict) -> None:
    apps = load_applications()
    apps.append(entry)
    APPS_FILE.write_text(json.dumps(apps, ensure_ascii=False, indent=2), encoding="utf-8")

def _verify_credentials(config: dict, username: str, password: str, selected_role: str) -> tuple[bool, str]:
    u = (username or "").strip().lower()
    rec = config.get("users", {}).get(u)
    if not rec:
        return False, "Username not found."
    if rec.get("password_hash") != _hash_password(password):
        return False, "Incorrect password."
    actual = "owner" if rec.get("role", "teacher") in ("owner", "admin") else rec.get("role", "teacher")
    expected = "owner" if selected_role == "owner" else selected_role
    if actual != expected:
        return False, f"This account belongs to {actual}, not {expected}."
    return True, ""

def require_login(config: dict) -> str | None:
    if st.session_state.get("auth_user") in config.get("users", {}):
        return st.session_state["auth_user"]
    st.title("Welcome to the Nursery")
    role = st.session_state.get("selected_entry_role", "owner")
    cols = st.columns(4)
    for i, rk in enumerate(["owner", "teacher", "parent", "apply"]):
        if cols[i].button(ROLE_LABELS[rk], key=f"role_btn_{rk}", type="primary" if role == rk else "secondary", use_container_width=True):
            st.session_state["selected_entry_role"] = rk
            st.rerun()
    st.divider()
    if role == "apply":
        with st.form("apply_form"):
            at = st.selectbox("Application Type", ["Teacher", "Parent"])
            fn = st.text_input("Full Name")
            ph = st.text_input("Phone / WhatsApp")
            det = st.text_input("Details")
            nt = st.text_area("Notes")
            if st.form_submit_button("Submit Application"):
                if not fn.strip() or not ph.strip():
                    st.error("Please enter full name and phone.")
                else:
                    save_application({"type": at, "name": fn.strip(), "phone": ph.strip(), "details": det.strip(), "notes": nt.strip(), "status": "pending"})
                    st.success("Application submitted.")
        return None
    st.subheader(f"Sign In - {ROLE_LABELS[role]}")
    with st.form("login_form"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        ok_btn = st.form_submit_button("Login")
    if ok_btn:
        ok, err = _verify_credentials(config, u, p, role)
        if ok:
            st.session_state["auth_user"] = u.strip().lower()
            st.rerun()
        else:
            st.error(err)
    return None

def render_access_sidebar_and_admin(config: dict, username: str) -> dict:
    rec = config["users"][username]
    role = "owner" if rec.get("role", "teacher") in ("owner", "admin") else rec.get("role", "teacher")
    st.sidebar.markdown(f"**Name:** {rec.get('name', username)}")
    st.sidebar.markdown(f"**Role:** {ROLE_LABELS.get(role, role)}")
    if st.sidebar.button("Logout", key="main_sidebar_logout_btn"):
        st.session_state.pop("auth_user", None)
        st.rerun()
    allowed = config["classes"] if role == "owner" else [c for c in rec.get("classes", []) if c in config["classes"]]
    if not allowed:
        st.warning("No classes assigned.")
        st.stop()
    sel_cls = st.sidebar.selectbox("Class / Page", allowed, key="main_sidebar_class_select")
    if role == "owner":
        with st.expander("Manage Classes & Teacher Access (Owner)"):
            changed = False
            for un, ud in config["users"].items():
                if ud.get("role") in ("owner", "admin"):
                    continue
                cur = [c for c in ud.get("classes", []) if c in config["classes"]]
                ch = st.multiselect(f"{ud.get('name', un)} ({un})", config["classes"], default=cur, key=f"perm_{un}")
                if ch != cur:
                    ud["classes"] = ch
                    changed = True
            nc = st.text_input("Add New Class", key="new_class_input").strip()
            if st.button("Save Changes", key="save_perms_btn"):
                if nc and nc not in config["classes"]:
                    config["classes"].append(nc)
                    for ud in config["users"].values():
                        if ud.get("role") in ("owner", "admin"):
                            ud["classes"] = list(config["classes"])
                    changed = True
                if changed:
                    save_access_config(config)
                    st.success("Saved.")
                    st.rerun()
        apps = load_applications()
        if apps:
            with st.expander(f"New Applications ({len(apps)})"):
                for item in apps:
                    st.write(f"- **{item.get('type')}**: {item.get('name')} | {item.get('phone')}")
    return {"username": username, "role": role, "class_name": sel_cls, "child_name": rec.get("child_name", "")}
