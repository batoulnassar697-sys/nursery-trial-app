import hashlib
import json
from pathlib import Path
import streamlit as st

ACCESS_FILE = Path(__file__).resolve().parent / "access_config.json"


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


DEFAULT_CONFIG = {
    "classes": ["Class A", "Class B", "Baby Class"],
    "users": {
        "admin": {
            "name": "إدارة الحضانة",
            "password_hash": _hash_password("admin123"),
            "role": "admin",
            "classes": ["Class A", "Class B", "Baby Class"],
        },
        "teacher_a1": {
            "name": "أ/ سارة",
            "password_hash": _hash_password("1234"),
            "role": "teacher",
            "classes": ["Class A"],
        },
        "teacher_a2": {
            "name": "أ/ منى",
            "password_hash": _hash_password("1234"),
            "role": "teacher",
            "classes": ["Class A"],
        },
        "teacher_b1": {
            "name": "أ/ هبة",
            "password_hash": _hash_password("1234"),
            "role": "teacher",
            "classes": ["Class B"],
        },
    },
}


def load_access_config() -> dict:
    if ACCESS_FILE.exists():
        try:
            data = json.loads(ACCESS_FILE.read_text(encoding="utf-8"))
            if "users" in data and "classes" in data:
                return data
        except Exception:
            pass
    ACCESS_FILE.write_text(json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2), encoding="utf-8")
    return DEFAULT_CONFIG


def save_access_config(config: dict) -> None:
    ACCESS_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def require_login(config: dict) -> str | None:
    if "auth_user" in st.session_state and st.session_state["auth_user"] in config["users"]:
        return st.session_state["auth_user"]

    st.subheader("تسجيل الدخول إلى نظام الحضانة")
    with st.form("login_form"):
        username = st.text_input("اسم المستخدم").strip().lower()
        password = st.text_input("كلمة المرور", type="password")
        submitted = st.form_submit_button("دخول")

    if submitted:
        user_rec = config["users"].get(username)
        if user_rec and user_rec.get("password_hash") == _hash_password(password):
            st.session_state["auth_user"] = username
            st.rerun()
        else:
            st.error("اسم المستخدم أو كلمة المرور غير صحيحة.")

    return None


def render_access_sidebar_and_admin(config: dict, username: str) -> str:
    user_rec = config["users"][username]
    role = user_rec.get("role", "teacher")

    st.sidebar.markdown(f"**المستخدم:** {user_rec.get('name', username)}")
    st.sidebar.markdown(f"**الدور:** {'إدارة الحضانة' if role == 'admin' else 'تيتشر'}")

    if st.sidebar.button("تسجيل الخروج"):
        st.session_state.pop("auth_user", None)
        st.rerun()

    if role == "admin":
        allowed_classes = config["classes"]
    else:
        allowed_classes = [c for c in user_rec.get("classes", []) if c in config["classes"]]

    if not allowed_classes:
        st.warning("لا توجد كلاسات مضافة لحسابك حالياً. يرجى التواصل مع إدارة الحضانة.")
        st.stop()

    selected_class = st.sidebar.selectbox("اختاري الكلاس / البيدج", allowed_classes)

    if role == "admin":
        with st.expander("إدارة صلاحيات الكلاسات والتيتشرز (إشراف الحضانة)"):
            st.markdown("**تعديل الكلاسات المسموحة لكل مستخدم:**")
            updated = False
            for uname, udata in config["users"].items():
                if udata.get("role") == "admin":
                    continue
                current_cls = [c for c in udata.get("classes", []) if c in config["classes"]]
                chosen = st.multiselect(
                    f"{udata.get('name', uname)} ({uname})",
                    options=config["classes"],
                    default=current_cls,
                    key=f"perm_{uname}",
                )
                if chosen != current_cls:
                    udata["classes"] = chosen
                    updated = True

            new_class = st.text_input("إضافة كلاس جديد", key="new_class_input").strip()
            if st.button("حفظ التعديلات", key="save_perms_btn"):
                if new_class and new_class not in config["classes"]:
                    config["classes"].append(new_class)
                    for udata in config["users"].values():
                        if udata.get("role") == "admin":
                            udata["classes"] = list(config["classes"])
                    updated = True
                if updated:
                    save_access_config(config)
                    st.success("تم حفظ صلاحيات الكلاسات بنجاح.")
                    st.rerun()

    return selected_class
