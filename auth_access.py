import hashlib
import json
from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
ACCESS_FILE = BASE_DIR / "access_config.json"
APPS_FILE = BASE_DIR / "applications.json"


def _hash_password(password: str) -> str:
    return hashlib.sha256((password or "").strip().encode("utf-8")).hexdigest()


def _build_default_config() -> dict:
    return {
        "classes": ["Class A", "Class B", "Baby Class"],
        "users": {
            "owner": {
                "name": "Owner",
                "password_hash": _hash_password("123"),
                "role": "owner",
                "classes": ["Class A", "Class B", "Baby Class"],
                "child_name": "",
            },
            "teacher_a1": {
                "name": "Teacher A1",
                "password_hash": _hash_password("111"),
                "role": "teacher",
                "classes": ["Class A"],
                "child_name": "",
            },
            "teacher_a2": {
                "name": "Teacher A2",
                "password_hash": _hash_password("1234"),
                "role": "teacher",
                "classes": ["Class A"],
                "child_name": "",
            },
            "teacher_b1": {
                "name": "Teacher B1",
                "password_hash": _hash_password("1234"),
                "role": "teacher",
                "classes": ["Class B"],
                "child_name": "",
            },
            "parent_1": {
                "name": "Parent Omar",
                "password_hash": _hash_password("222"),
                "role": "parent",
                "classes": ["Class A"],
                "child_name": "Omar",
            },
        },
    }


ROLE_LABELS = {
    "owner": "Owner",
    "teacher": "Teacher",
    "parent": "Parent",
    "apply": "Apply",
}


def load_access_config() -> dict:
    default_cfg = _build_default_config()
    if ACCESS_FILE.exists():
        try:
            data = json.loads(ACCESS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "users" in data and "classes" in data:
                return data
        except Exception:
            pass
    ACCESS_FILE.write_text(json.dumps(default_cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return default_cfg


def save_access_config(config: dict) -> None:
    ACCESS_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def load_applications() -> list:
    if APPS_FILE.exists():
        try:
            data = json.loads(APPS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []


def save_application(entry: dict) -> None:
    apps = load_applications()
    apps.append(entry)
    APPS_FILE.write_text(json.dumps(apps, ensure_ascii=False, indent=2), encoding="utf-8")


def _verify_credentials(config: dict, username: str, password: str, selected_role: str) -> tuple[bool, str]:
    uname = (username or "").strip().lower()
    user_rec = config.get("users", {}).get(uname)
    if not user_rec:
        return False, "Username not found."

    if user_rec.get("password_hash") != _hash_password(password):
        return False, "Incorrect password."

    raw_role = user_rec.get("role", "teacher")
    actual_role = "owner" if raw_role in ("owner", "admin") else raw_role
    expected_role = "owner" if selected_role == "owner" else selected_role

    if actual_role != expected_role:
        return False, f"This account belongs to '{actual_role}', not '{expected_role}'."

    return True, ""


def require_login(config: dict) -> str | None:
    if "auth_user" in st.session_state and st.session_state["auth_user"] in config.get("users", {}):
        return st.session_state["auth_user"]

    st.title("Welcome to the Nursery")
    st.markdown("Choose your role to sign in or apply:")

    selected_role = st.session_state.get("selected_entry_role", "owner")
    cols = st.columns(4)
    role_order = ["owner", "teacher", "parent", "apply"]
    for idx, r_key in enumerate(role_order):
        btn_type = "primary" if selected_role == r_key else "secondary"
        if cols[idx].button(ROLE_LABELS[r_key], key=f"role_btn_{r_key}", type=btn_type, use_container_width=True):
            st.session_state["selected_entry_role"] = r_key
            st.rerun()

    st.divider()

    if selected_role == "apply":
        st.subheader("New Application")
        with st.form("apply_form"):
            applicant_type = st.selectbox("Application Type", ["Teacher", "Parent"])
            full_name = st.text_input("Full Name")
            phone = st.text_input("Phone / WhatsApp")
            child_or_exp = st.text_input("Child Name & Age (Parent) or Class / Experience (Teacher)")
            notes = st.text_area("Notes")
            send_app = st.form_submit_button("Submit Application")

        if send_app:
            if not full_name.strip() or not phone.strip():
                st.error("Please enter your full name and phone number.")
            else:
                save_application(
                    {
                        "type": applicant_type,
                        "name": full_name.strip(),
                        "phone": phone.strip(),
                        "details": child_or_exp.strip(),
                        "notes": notes.strip(),
                        "status": "pending",
                    }
                )
                st.success("Application submitted! The nursery administration will contact you soon.")
        return None

    st.subheader(f"Sign In — {ROLE_LABELS[selected_role]}")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")

    if submitted:
        ok, err_msg = _verify_credentials(config, username, password, selected_role)
        if ok:
            st.session_state["auth_user"] = username.strip().lower()
            st.rerun()
        else:
            st.error(err_msg)

    return None


def render_access_sidebar_and_admin(config: dict, username: str) -> dict:
    user_rec = config["users"][username]
    raw_role = user_rec.get("role", "teacher")
    role = "owner" if raw_role in ("owner", "admin") else raw_role

    st.sidebar.markdown(f"**Name:** {user_rec.get('name', username)}")
    st.sidebar.markdown(f"**Role:** {ROLE_LABELS.get(role, role)}")

    _run_id = st.session_state.get("_auth_run_id", 0) + 1
    st.session_state["_auth_run_id"] = _run_id
    if st.sidebar.button("Logout", key=f"auth_logout_btn_{_run_id}"):
        st.session_state.pop("auth_user", None)
        st.rerun()

    if role == "owner":
        allowed_classes = config["classes"]
    else:
        allowed_classes = [c for c in user_rec.get("classes", []) if c in config["classes"]]

    if not allowed_classes:
        st.warning("No classes are assigned to your account yet.")
        st.stop()

    selected_class = st.sidebar.selectbox("Class / Page", allowed_classes)

    if role == "owner":
        with st.expander("Manage Classes & Teacher Access (Owner)"):
            updated = False
            for uname, udata in config["users"].items():
                if udata.get("role") in ("owner", "admin"):
                    continue
                current_cls = [c for c in udata.get("classes", []) if c in config["classes"]]
                chosen = st.multiselect(
                    f"{udata.get('name', uname)} ({uname}) — {udata.get('role')}",
                    options=config["classes"],
                    default=current_cls,
                    key=f"perm_{uname}",
                )
                if chosen != current_cls:
                    udata["classes"] = chosen
                    updated = True

            new_class = st.text_input("Add New Class", key="new_class_input").strip()
            if st.button("Save Changes", key="save_perms_btn"):
                if new_class and new_class not in config["classes"]:
                    config["classes"].append(new_class)
                    for udata in config["users"].values():
                        if udata.get("role") in ("owner", "admin"):
                            udata["classes"] = list(config["classes"])
                    updated = True
                if updated:
                    save_access_config(config)
                    st.success("Access settings saved.")
                    st.rerun()

        apps = load_applications()
        if apps:
            with st.expander(f"New Applications ({len(apps)})"):
                for app_item in apps:
                    st.write(
                        f"- **{app_item.get('type')}**: {app_item.get('name')} | Phone: {app_item.get('phone')} | {app_item.get('details')}"
                    )

    return {
        "username": username,
        "role": role,
        "class_name": selected_class,
        "child_name": user_rec.get("child_name", ""),
    }
