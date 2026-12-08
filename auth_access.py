import hashlib, json, os, re
from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
ACCESS_FILE = BASE_DIR / "access_config.json"
APPS_FILE = BASE_DIR / "applications.json"
ROLE_LABELS = {
    "owner": "Owner",
    "teacher": "Teacher",
    "assistant": "Assistant",
    "parent": "Parent",
}

def _child_to_username(child_name: str, existing_users: dict) -> str:
    base = re.sub(r"[^\w]+", "_", (child_name or "").strip().lower(), flags=re.UNICODE).strip("_")
    if not base:
        base = "parent_child"
    candidate = base
    idx = 2
    while candidate in existing_users:
        candidate = f"{base}_{idx}"
        idx += 1
    return candidate

def _username_to_child_guess(username: str) -> str:
    clean = re.sub(r"^parent[_\s-]+", "", (username or "").strip().lower())
    clean = re.sub(r"[_\s]+", " ", clean).strip()
    return clean.title() if clean else ""

def _hash_password(password: str) -> str:
    return hashlib.sha256((password or "").strip().encode("utf-8")).hexdigest()

def _build_default_config() -> dict:
    classes = ["Class A", "Class B", "Baby Class"]
    return {
        "classes": classes,
        "users": {
            "owner": {"name": "Owner", "password_hash": _hash_password("123"), "role": "owner", "classes": list(classes), "child_name": ""},
            "teacher_a1": {"name": "Teacher A1", "password_hash": _hash_password("111"), "role": "teacher", "classes": ["Class A"], "child_name": ""},
            "assistant_a1": {"name": "Assistant A1", "password_hash": _hash_password("112"), "role": "assistant", "classes": ["Class A"], "child_name": ""},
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
    try:
        from db_store import Save_db, Load_db
        db = Load_db()
        db["access_config"] = config
        Save_db(db)
    except Exception:
        pass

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

def _resolve_login_key(config: dict, identifier: str) -> str:
    raw = (identifier or "").strip().lower()
    users = config.get("users", {})
    if raw in users:
        return raw
    for uname, urec in users.items():
        if str(urec.get("role", "")).strip().lower() == "parent":
            cname = str(urec.get("child_name", "")).strip().lower()
            if cname and cname == raw:
                return uname
    return raw

def _verify_credentials(config: dict, username: str, password: str) -> tuple[bool, str]:
    u = _resolve_login_key(config, username)
    rec = config.get("users", {}).get(u)
    if not rec:
        return False, "Username not found."
    if rec.get("password_hash") != _hash_password(password):
        return False, "Incorrect password."
    return True, ""

def require_login(config: dict) -> str | None:
    if st.session_state.get("auth_user") in config.get("users", {}):
        return st.session_state["auth_user"]

    st.title("Nursery Child Application")
    st.caption("Public registration is open for new child applications. Staff and parent portals require sign-in.")

    with st.form("child_apply_form"):
        child_name = st.text_input("Child Full Name")
        age = st.text_input("Child Age")
        parent_name = st.text_input("Parent / Guardian Name")
        phone = st.text_input("Phone / WhatsApp")
        address = st.text_input("Home Address")
        notes = st.text_area("Notes / Allergies")
        submitted_app = st.form_submit_button("Submit Child Application")

    if submitted_app:
        if not child_name.strip() or not phone.strip():
            st.error("Please enter child name and phone number.")
        else:
            save_application({
                "type": "New Child",
                "child_name": child_name.strip(),
                "name": child_name.strip(),
                "age": age.strip(),
                "parent_name": parent_name.strip(),
                "phone": phone.strip(),
                "address": address.strip(),
                "details": f"Age: {age.strip()} | Parent: {parent_name.strip()}",
                "notes": notes.strip(),
                "status": "Pending Contact (Working Days 9 AM - 4 PM)",
            })
            st.success("Application received! The nursery will contact you soon.")

    st.divider()
    st.subheader("Staff / Parent Login")
    with st.form("login_form"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        ok_btn = st.form_submit_button("Login")
    if ok_btn:
        ok, err = _verify_credentials(config, u, p)
        if ok:
            st.session_state["auth_user"] = _resolve_login_key(config, u)
            st.rerun()
        else:
            st.error(err)

    return None

def render_access_sidebar_and_admin(config: dict, username: str) -> dict:
    config.setdefault("classes", ["Class A", "Class B", "Baby Class"])
    config.setdefault("users", {})
    rec = config["users"][username]
    raw_role = str(rec.get("role", "teacher")).strip().lower()
    role = "owner" if raw_role in ("owner", "admin") else raw_role
    if role not in ROLE_LABELS:
        role = "teacher"

    st.sidebar.markdown(f"**Name:** {rec.get('name', username)}")
    st.sidebar.markdown(f"**Role:** {ROLE_LABELS.get(role, role)}")
    if role == "parent" and rec.get("child_name"):
        st.sidebar.markdown(f"**Child:** {rec.get('child_name')}")

    if st.sidebar.button("Logout", key="main_sidebar_logout_btn"):
        st.session_state.pop("auth_user", None)
        st.rerun()

    allowed = config["classes"] if role == "owner" else [c for c in rec.get("classes", []) if c in config["classes"]]
    if role == "parent" and not allowed and config["classes"]:
        allowed = [config["classes"][0]]
    if not allowed:
        st.warning("No classes assigned.")
        st.stop()

    sel_cls = st.sidebar.selectbox("Class / Page", allowed, key="main_sidebar_class_select")

    if role == "owner":
        with st.expander("Manage Classes & Accounts (Owner)"):
            nc = st.text_input("Add New Class", key="new_class_input").strip()
            if st.button("Add Class", key="add_class_btn"):
                if nc and nc not in config["classes"]:
                    config["classes"].append(nc)
                    for ud in config["users"].values():
                        if ud.get("role") in ("owner", "admin"):
                            ud["classes"] = list(config["classes"])
                    save_access_config(config)
                    st.success(f"Class '{nc}' added.")
                    st.rerun()

            if config["classes"]:
                st.markdown("**Edit or Delete Existing Class**")
                target_cls = st.selectbox("Select Class to Edit/Delete", config["classes"], key="edit_del_class_sel")
                renamed_cls = st.text_input("New Class Name", value=target_cls, key="rename_class_input").strip()
                c_ren, c_del = st.columns(2)
                with c_ren:
                    if st.button("Rename Class", key="rename_class_btn"):
                        if renamed_cls and renamed_cls != target_cls and renamed_cls not in config["classes"]:
                            idx_c = config["classes"].index(target_cls)
                            config["classes"][idx_c] = renamed_cls
                            for ud in config["users"].values():
                                if isinstance(ud.get("classes"), list):
                                    ud["classes"] = [renamed_cls if x == target_cls else x for x in ud["classes"]]
                            save_access_config(config)
                            st.success(f"Renamed '{target_cls}' to '{renamed_cls}'.")
                            st.rerun()
                with c_del:
                    if st.button("Delete Class", key="delete_class_btn"):
                        config["classes"] = [x for x in config["classes"] if x != target_cls]
                        if not config["classes"]:
                            config["classes"] = ["General Class"]
                        for ud in config["users"].values():
                            if isinstance(ud.get("classes"), list):
                                ud["classes"] = [x for x in ud["classes"] if x != target_cls]
                        save_access_config(config)
                        st.success(f"Deleted class '{target_cls}'.")
                        st.rerun()

            st.markdown("**Create New Account (Parent / Teacher / Assistant)**")
            with st.form("create_user_form", clear_on_submit=True):
                new_un = st.text_input("Username")
                new_name = st.text_input("Display Name")
                new_pw = st.text_input("Password", type="password")
                new_role = st.selectbox("Account Role", ["parent", "teacher", "assistant"], format_func=lambda r: ROLE_LABELS[r])
                new_classes = st.multiselect("Assigned Classes", config["classes"], default=[sel_cls] if sel_cls in config["classes"] else [])
                if st.form_submit_button("Create Account"):
                    un_clean = (new_un or "").strip().lower()
                    if not un_clean or not (new_pw or "").strip():
                        st.error("Please enter username and password.")
                    elif un_clean in config["users"]:
                        st.error("Username already exists.")
                    else:
                        config["users"][un_clean] = {
                            "name": (new_name or un_clean).strip(),
                            "password_hash": _hash_password(new_pw),
                            "role": new_role,
                            "classes": new_classes if new_classes else list(config["classes"][:1]),
                            "child_name": _username_to_child_guess(un_clean) if new_role == "parent" else "",
                        }
                        save_access_config(config)
                        st.success(f"Account '{un_clean}' created.")
                        st.rerun()

            st.markdown("**Manage Teachers, Assistants & Parents**")
            changed = False
            for un, ud in list(config["users"].items()):
                if ud.get("role") in ("owner", "admin"):
                    continue
                cur = [c for c in ud.get("classes", []) if c in config["classes"]]
                u_col1, u_col2 = st.columns([4, 1])
                with u_col1:
                    ch = st.multiselect(f"{ud.get('name', un)} ({un} - {ud.get('role')})", config["classes"], default=cur, key=f"perm_{un}")
                    if ch != cur:
                        ud["classes"] = ch
                        changed = True
                with u_col2:
                    st.write("")
                    if st.button("Delete", key=f"del_user_{un}"):
                        config["users"].pop(un, None)
                        save_access_config(config)
                        st.success(f"Deleted user '{un}'.")
                        st.rerun()

            if st.button("Save User Changes", key="save_perms_btn") and changed:
                save_access_config(config)
                st.success("Saved.")
                st.rerun()

        apps = load_applications()
        if apps:
            with st.expander(f"New Applications ({len(apps)})"):
                for item in apps:
                    st.write(f"- **{item.get('child_name') or item.get('name')}** | Age: {item.get('age', '')} | Phone: {item.get('phone', '')}")

    derived_child = rec.get("child_name") or (_username_to_child_guess(username) if role == "parent" else "")
    return {
        "username": username,
        "role": role,
        "class_name": sel_cls,
        "child_name": derived_child,
    }
