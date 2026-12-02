import hashlib
import json
from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
ACCESS_FILE = BASE_DIR / "access_config.json"
APPS_FILE = BASE_DIR / "applications.json"


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


DEFAULT_CONFIG = {
    "classes": ["Class A", "Class B", "Baby Class"],
    "users": {
        "owner": {
            "name": "أونر / إدارة الحضانة",
            "password_hash": _hash_password("owner123"),
            "role": "owner",
            "classes": ["Class A", "Class B", "Baby Class"],
            "child_name": "",
        },
        "teacher_a1": {
            "name": "أ/ سارة",
            "password_hash": _hash_password("1234"),
            "role": "teacher",
            "classes": ["Class A"],
            "child_name": "",
        },
        "teacher_a2": {
            "name": "أ/ منى",
            "password_hash": _hash_password("1234"),
            "role": "teacher",
            "classes": ["Class A"],
            "child_name": "",
        },
        "teacher_b1": {
            "name": "أ/ هبة",
            "password_hash": _hash_password("1234"),
            "role": "teacher",
            "classes": ["Class B"],
            "child_name": "",
        },
        "parent_1": {
            "name": "ولي أمر - عمر",
            "password_hash": _hash_password("parent123"),
            "role": "parent",
            "classes": ["Class A"],
            "child_name": "عمر",
        },
    },
}

ROLE_LABELS = {
    "owner": "أونر / إدارة الحضانة",
    "teacher": "تيتشر",
    "parent": "بيرنت",
    "apply": "عايز أقدم",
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


def require_login(config: dict) -> str | None:
    if "auth_user" in st.session_state and st.session_state["auth_user"] in config["users"]:
        return st.session_state["auth_user"]

    st.title("أهلاً بكِ في الحضانة")
    st.markdown("اختاري صفتك للدخول أو التقديم:")

    selected_role = st.session_state.get("selected_entry_role", "teacher")
    cols = st.columns(4)
    role_order = ["owner", "teacher", "parent", "apply"]
    for idx, r_key in enumerate(role_order):
        btn_type = "primary" if selected_role == r_key else "secondary"
        if cols[idx].button(ROLE_LABELS[r_key], key=f"role_btn_{r_key}", type=btn_type, use_container_width=True):
            st.session_state["selected_entry_role"] = r_key
            st.rerun()

    st.divider()

    if selected_role == "apply":
        st.subheader("نموذج تقديم جديد")
        with st.form("apply_form"):
            applicant_type = st.selectbox("نوع التقديم", ["تيتشر", "بيرنت"])
            full_name = st.text_input("الاسم بالكامل")
            phone = st.text_input("رقم الهاتف / واتساب")
            child_or_exp = st.text_input("اسم الطفل وعمره (للبيرنت) أو الكلاس/الخبرة (للتيتشر)")
            notes = st.text_area("ملاحظات إضافية")
            send_app = st.form_submit_button("إرسال طلب التقديم")

        if send_app:
            if not full_name.strip() or not phone.strip():
                st.error("يرجى إدخال الاسم ورقم الهاتف.")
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
                st.success("تم إرسال طلبك بنجاح! ستتواصل معكِ إدارة الحضانة قريباً.")
        return None

    st.subheader(f"تسجيل الدخول — {ROLE_LABELS[selected_role]}")
    with st.form("login_form"):
        username = st.text_input("اسم المستخدم").strip().lower()
        password = st.text_input("كلمة المرور", type="password")
        submitted = st.form_submit_button("دخول")

    if submitted:
        user_rec = config["users"].get(username)
        expected_role = "owner" if selected_role == "owner" else selected_role
        actual_role = "owner" if (user_rec and user_rec.get("role") in ("owner", "admin")) else (user_rec.get("role") if user_rec else "")

        if user_rec and user_rec.get("password_hash") == _hash_password(password) and actual_role == expected_role:
            st.session_state["auth_user"] = username
            st.rerun()
        else:
            st.error("تأكدي من اسم المستخدم وكلمة المرور ومن اختيار الصفة الصحيحة.")

    return None


def render_access_sidebar_and_admin(config: dict, username: str) -> dict:
    user_rec = config["users"][username]
    raw_role = user_rec.get("role", "teacher")
    role = "owner" if raw_role in ("owner", "admin") else raw_role

    st.sidebar.markdown(f"**الاسم:** {user_rec.get('name', username)}")
    st.sidebar.markdown(f"**الصفة:** {ROLE_LABELS.get(role, role)}")

    if st.sidebar.button("تسجيل الخروج"):
        st.session_state.pop("auth_user", None)
        st.rerun()

    if role == "owner":
        allowed_classes = config["classes"]
    else:
        allowed_classes = [c for c in user_rec.get("classes", []) if c in config["classes"]]

    if not allowed_classes:
        st.warning("لا توجد كلاسات مرتبطة بحسابك حالياً. يرجى التواصل مع الإدارة.")
        st.stop()

    selected_class = st.sidebar.selectbox("الكلاس / البيدج", allowed_classes)

    if role == "owner":
        with st.expander("إدارة الكلاسات وصلاحيات التيتشرز (الأونر)"):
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

            new_class = st.text_input("إضافة كلاس جديد", key="new_class_input").strip()
            if st.button("حفظ الصلاحيات", key="save_perms_btn"):
                if new_class and new_class not in config["classes"]:
                    config["classes"].append(new_class)
                    for udata in config["users"].values():
                        if udata.get("role") in ("owner", "admin"):
                            udata["classes"] = list(config["classes"])
                    updated = True
                if updated:
                    save_access_config(config)
                    st.success("تم حفظ التعديلات بنجاح.")
                    st.rerun()

        apps = load_applications()
        if apps:
            with st.expander(f"طلبات التقديم الجديدة ({len(apps)})"):
                for app_item in apps:
                    st.write(
                        f"- **{app_item.get('type')}**: {app_item.get('name')} | هاتف: {app_item.get('phone')} | {app_item.get('details')}"
                    )

    return {
        "username": username,
        "role": role,
        "class_name": selected_class,
        "child_name": user_rec.get("child_name", ""),
    }
