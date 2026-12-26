import streamlit as st

def _auth_bi(ar: str, en: str) -> str:
    return ar if st.session_state.get("ui_lang", "العربية") == "العربية" else en

import hashlib, json, os, re
from pathlib import Path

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

def _merge_configs(base: dict, override: dict) -> dict:
    base = base if isinstance(base, dict) else {}
    override = override if isinstance(override, dict) else {}
    classes = list(dict.fromkeys(list(base.get("classes", [])) + list(override.get("classes", []))))
    users = {}
    for src_cfg in (base, override):
        for uname, urec in (src_cfg.get("users") or {}).items():
            if isinstance(urec, dict):
                prev = users.get(uname, {})
                users[uname] = {**prev, **urec}
    return {
        **base,
        **override,
        "classes": classes,
        "users": users,
    }


def load_access_config() -> dict:
    file_cfg = {}
    if ACCESS_FILE.exists():
        try:
            file_cfg = json.loads(ACCESS_FILE.read_text(encoding="utf-8"))
        except Exception:
            file_cfg = {}
    db_cfg = {}
    try:
        from db_store import Load_db
        db = Load_db()
        if isinstance(db, dict) and isinstance(db.get("access_config"), dict):
            db_cfg = db["access_config"]
    except Exception:
        db_cfg = {}
    merged = _merge_configs(db_cfg or _default_config(), file_cfg or {})
    if not merged.get("users"):
        merged = _default_config()
    return merged


def _sync_to_db(config: dict) -> None:
    try:
        from db_store import Load_db, Save_db
        db = Load_db()
        if isinstance(db, dict):
            db["access_config"] = config
            Save_db(db)
    except Exception:
        pass


def save_access_config(config: dict) -> None:
    cfg = config if isinstance(config, dict) else _default_config()
    ACCESS_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    _sync_to_db(cfg)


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

def _norm_id(s: str) -> str:
    return "".join(str(s or "").strip().lower().replace("_", " ").split())

def _resolve_login_key(config: dict, identifier: str) -> str:
    raw = (identifier or "").strip().lower()
    raw_norm = _norm_id(raw)
    users = config.get("users", {})
    if raw in users:
        return raw
    for uname, urec in users.items():
        if str(urec.get("role", "")).strip().lower() == "parent":
            candidates = [
                urec.get("child_name", ""),
                urec.get("name", ""),
                uname,
            ]
            linked = urec.get("linked_children") or []
            if isinstance(linked, list):
                candidates.extend(linked)
            elif isinstance(linked, str):
                candidates.extend([x.strip() for x in linked.split(",") if x.strip()])
            for c in candidates:
                c_str = str(c or "").strip().lower()
                if c_str and (c_str == raw or _norm_id(c_str) == raw_norm):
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

    is_ar = st.session_state.get("ui_lang", "العربية") == "العربية"
    dir_attr = "rtl" if is_ar else "ltr"
    align_css = "right" if is_ar else "left"
    brand_name = "أكاديمية ميس مامي البريطانية" if is_ar else "Miss Mamy British Academy"
    hero_title = "بوابة أولياء الأمور والإدارة والتقديم" if is_ar else "Parent Portal, Staff Login & Admissions"
    hero_sub = (
        "تسجيل الدخول مخصص لأولياء الأمور والمعلمين والإدارة، والتقديم متاح للطلبات الجديدة."
        if is_ar
        else "Sign-in is for parents, teachers, and administration; public registration is open for new children."
    )

    st.markdown(
        f"""
        <style>
            .mm-auth-hero {{
                background: linear-gradient(125deg, #173f63 0%, #1d4f7c 58%, #c9568b 150%);
                color: #ffffff !important;
                border-radius: 22px;
                padding: 1.3rem 1.55rem;
                margin: 0.35rem 0 1.15rem 0;
                box-shadow: 0 14px 30px rgba(23, 63, 99, 0.18);
                border: 1px solid rgba(255, 255, 255, 0.18);
                direction: {dir_attr};
                text-align: {align_css};
            }}
            .mm-auth-hero h1, .mm-auth-hero p, .mm-auth-hero div {{
                color: #ffffff !important;
                margin: 0;
            }}
            .mm-section-card {{
                background: linear-gradient(135deg, rgba(29, 79, 124, 0.06) 0%, rgba(201, 86, 139, 0.06) 100%);
                border: 1px solid #dce6f0;
                border-right: 5px solid #1d4f7c;
                border-radius: 18px;
                padding: 1rem 1.25rem;
                margin: 0.85rem 0 0.65rem 0;
                direction: {dir_attr};
                text-align: {align_css};
            }}
            .mm-section-card.admissions {{
                border-right-color: #c9568b;
            }}
            .mm-section-card h3, .mm-section-card p {{
                margin: 0;
                color: #173f63;
            }}
            .mm-section-card p {{
                margin-top: 0.3rem;
                font-size: 0.92rem;
                color: #374151;
            }}
            [data-testid="stForm"] {{
                background: linear-gradient(180deg, #e7f2fc 0%, #d4e6f6 100%) !important;
                border: 1.5px solid #93bce0 !important;
                border-radius: 22px !important;
                padding: 1.4rem 1.55rem !important;
                box-shadow: 0 12px 30px rgba(23, 63, 99, 0.09) !important;
                direction: {dir_attr};
                text-align: {align_css};
            }}
            [data-testid="stForm"] label,
            [data-testid="stForm"] .stMarkdown,
            [data-testid="stForm"] p {{
                text-align: {align_css} !important;
            }}
            [data-testid="stForm"] button[type="submit"] {{
                background: linear-gradient(135deg, #173f63 0%, #1d4f7c 65%, #2563eb 100%) !important;
                color: #ffffff !important;
                border: none !important;
                border-radius: 12px !important;
                font-weight: 700 !important;
                padding: 0.58rem 1.25rem !important;
                box-shadow: 0 8px 18px rgba(29, 79, 124, 0.18) !important;
            }}
        </style>
        <div class="mm-auth-hero">
            <div style="font-size: 0.85rem; font-weight: 700; opacity: 0.94; margin-bottom: 0.3rem;">🏫 {brand_name}</div>
            <h1 style="font-size: 1.5rem; font-weight: 800; line-height: 1.25;">{hero_title}</h1>
            <p style="font-size: 0.94rem; opacity: 0.95; margin-top: 0.38rem;">{hero_sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 1) بوابة أولياء الأمور -> رأس مدمج مباشرة فوق بوكس تسجيل الدخول
    portal_title = "👨‍👩‍👧 بوابة أولياء الأمور والإدارة" if is_ar else "👨‍👩‍👧 Parents & Staff Portal"
    portal_desc = (
        "سجّل دخولك لمتابعة التقارير اليومية، النجوم، والصور حسب صلاحيات حسابك."
        if is_ar
        else "Sign in to view daily reports, stars, and classroom media for your account."
    )
    with st.form("login_form"):
        st.markdown(
            f"""
            <div style="
                background: linear-gradient(125deg, #173f63 0%, #1d4f7c 100%);
                color: #ffffff;
                border-radius: 16px;
                padding: 1rem 1.25rem;
                margin: -0.35rem -0.35rem 1rem -0.35rem;
                direction: {dir_attr};
                text-align: {align_css};
                box-shadow: 0 8px 20px rgba(23, 63, 99, 0.16);
            ">
                <div style="font-size: 1.15rem; font-weight: 800; color: #ffffff;">{portal_title}</div>
                <div style="font-size: 0.9rem; opacity: 0.95; color: #ffffff; margin-top: 0.25rem;">{portal_desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        u = st.text_input(_auth_bi("اسم المستخدم", "Username"))
        p = st.text_input(_auth_bi("كلمة المرور", "Password"), type="password")
        ok_btn = st.form_submit_button("تسجيل الدخول" if is_ar else "Login")
    if ok_btn:
        ok, err = _verify_credentials(config, u, p)
        if ok:
            st.session_state["auth_user"] = _resolve_login_key(config, u)
            st.rerun()
        else:
            st.error(err)
    st.divider()

    # 2) تعريف ميس مامي -> تحته التقديم بنفس الشكل
    about_title = "🏫 عن أكاديمية ميس مامي البريطانية" if is_ar else "🏫 About Miss Mamy British Academy"
    about_desc = (
        "بيئة تعليمية بريطانية آمنة تهتم بالرعاية اليومية والأنشطة التفاعلية. قدّم بيانات طفلك وسنتواصل معك قريبًا."
        if is_ar
        else "A safe British early-years environment focused on daily care and interactive learning. Submit your child's details below."
    )
    admission_badge = "📝 نموذج تقديم طفل جديد" if is_ar else "📝 New Child Admission Form"
    st.markdown(
        f"""
        <div class="mm-section-card admissions">
            <div style="display:inline-block;font-size:0.78rem;font-weight:800;color:#c9568b;background:rgba(201,86,139,0.12);padding:0.2rem 0.65rem;border-radius:999px;margin-bottom:0.45rem;">{admission_badge}</div>
            <h3>{about_title}</h3>
            <p>{about_desc}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.form("child_apply_form"):
        child_name = st.text_input("الاسم الكامل للطفل" if is_ar else "Child Full Name")
        age = st.text_input("عمر الطفل" if is_ar else "Child Age")
        parent_name = st.text_input("اسم ولي الأمر" if is_ar else "Parent / Guardian Name")
        phone = st.text_input("رقم الهاتف / واتساب" if is_ar else "Phone / WhatsApp")
        address = st.text_input("عنوان السكن" if is_ar else "Home Address")
        notes = st.text_area("ملاحظات أو حساسية" if is_ar else "Notes / Allergies")
        submitted_app = st.form_submit_button("إرسال طلب التقديم" if is_ar else "Submit Child Application")

    if submitted_app:
        if not child_name.strip() or not phone.strip():
            st.error("يرجى إدخال اسم الطفل ورقم الهاتف." if is_ar else "Please enter child name and phone number.")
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
            st.success(_auth_bi("تم استلام الطلب بنجاح! ستتواصل معك الحضانة قريباً.", "Application received! The nursery will contact you soon."))

    return None

def _load_db_children() -> dict:
    try:
        from db_store import Load_db
        db = Load_db()
        if isinstance(db, dict) and isinstance(db.get("children"), dict):
            return db["children"]
    except Exception:
        pass
    return {}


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
        st.warning(_auth_bi("لا توجد فصول مضافة بعد.", "No classes assigned."))
        st.stop()

    sel_cls = st.sidebar.selectbox("Class / Page", allowed, key="main_sidebar_class_select")

    if role == "owner":
        with st.expander("Manage Classes & Accounts (Owner)"):
            nc = st.text_input(_auth_bi("إضافة فصل جديد", "Add New Class"), key="new_class_input").strip()
            if st.button(_auth_bi("إضافة فصل", "Add Class"), key="add_class_btn"):
                if nc and nc not in config["classes"]:
                    config["classes"].append(nc)
                    for ud in config["users"].values():
                        if ud.get("role") in ("owner", "admin"):
                            ud["classes"] = list(config["classes"])
                    save_access_config(config)
                    st.success(_auth_bi(f"تم إضافة الفصل '{nc}'.", f"Class '{nc}' added."))
                    st.rerun()

            if config["classes"]:
                st.markdown(_auth_bi("**تعديل أو حذف فصل حالي**", "**Edit or Delete Existing Class**"))
                target_cls = st.selectbox(_auth_bi("اختر الفصل للتعديل أو الحذف", "Select Class to Edit/Delete"), config["classes"], key="edit_del_class_sel")
                renamed_cls = st.text_input(_auth_bi("اسم الفصل الجديد", "New Class Name"), value=target_cls, key="rename_class_input").strip()
                c_ren, c_del = st.columns(2)
                with c_ren:
                    if st.button(_auth_bi("تغيير اسم الفصل", "Rename Class"), key="rename_class_btn"):
                        if renamed_cls and renamed_cls != target_cls and renamed_cls not in config["classes"]:
                            idx_c = config["classes"].index(target_cls)
                            config["classes"][idx_c] = renamed_cls
                            for ud in config["users"].values():
                                if isinstance(ud.get("classes"), list):
                                    ud["classes"] = [renamed_cls if x == target_cls else x for x in ud["classes"]]
                            save_access_config(config)
                            st.success(_auth_bi(f"تم تغيير اسم '{target_cls}' إلى '{renamed_cls}'.", f"Renamed '{target_cls}' to '{renamed_cls}'."))
                            st.rerun()
                with c_del:
                    if st.button(_auth_bi("حذف الفصل", "Delete Class"), key="delete_class_btn"):
                        config["classes"] = [x for x in config["classes"] if x != target_cls]
                        if not config["classes"]:
                            config["classes"] = ["General Class"]
                        for ud in config["users"].values():
                            if isinstance(ud.get("classes"), list):
                                ud["classes"] = [x for x in ud["classes"] if x != target_cls]
                        save_access_config(config)
                        st.success(_auth_bi(f"تم حذف الفصل '{target_cls}'.", f"Deleted class '{target_cls}'."))
                        st.rerun()

            st.markdown(_auth_bi("**إنشاء حساب جديد (ولي أمر / معلمة / مساعدة)**", "**Create New Account (Parent / Teacher / Assistant)**"))
            _db_children = _load_db_children()
            _child_opts = [""] + [f"{ch.get('name', cid)} ({cid})" for cid, ch in _db_children.items()]
            _child_map = {f"{ch.get('name', cid)} ({cid})": (cid, ch.get("name", cid)) for cid, ch in _db_children.items()}

            with st.form("create_user_form", clear_on_submit=True):
                new_un = st.text_input(_auth_bi("اسم المستخدم الجديد", "Username"))
                new_name = st.text_input(_auth_bi("الاسم الظاهر", "Display Name"))
                new_pw = st.text_input(_auth_bi("كلمة المرور الجديدة", "Password"), type="password")
                new_role = st.selectbox(_auth_bi("نوع الحساب", "Account Role"), ["parent", "teacher", "assistant"], format_func=lambda r: ROLE_LABELS[r])
                new_child_opt = st.selectbox(
                    _auth_bi("ربط بطفل (لولي الأمر)", "Link Child (for Parent)"),
                    _child_opts,
                    format_func=lambda x: _auth_bi("— بدون ربط —", "— None —") if x == "" else x,
                )
                new_classes = st.multiselect("Assigned Classes", config["classes"], default=[sel_cls] if sel_cls in config["classes"] else [])
                if st.form_submit_button("Create Account"):
                    un_clean = (new_un or "").strip().lower()
                    if not un_clean or not (new_pw or "").strip():
                        st.error(_auth_bi("يرجى إدخال اسم المستخدم وكلمة المرور.", "Please enter username and password."))
                    elif un_clean in config["users"]:
                        st.error(_auth_bi("اسم المستخدم موجود بالفعل.", "Username already exists."))
                    else:
                        _sel_cid, _sel_cname = _child_map.get(new_child_opt, ("", ""))
                        config["users"][un_clean] = {
                            "name": (new_name or _sel_cname or un_clean).strip(),
                            "password_hash": _hash_password(new_pw),
                            "role": new_role,
                            "child_name": (_sel_cname or _username_to_child_guess(un_clean)) if new_role == "parent" else "",
                            "linked_children": ([_sel_cid] if (new_role == "parent" and _sel_cid) else []),
                            "classes": new_classes if new_classes else list(config["classes"][:1]),
                        }
                        save_access_config(config)
                        st.success(_auth_bi(f"تم إنشاء الحساب '{un_clean}'.", f"Account '{un_clean}' created."))
                        st.rerun()

            st.markdown(_auth_bi("**فهرس وإدارة جميع الحسابات**", "**Accounts Directory & Management**"))
            _users_all = config.get("users", {})
            _teachers_list = [(u, d) for u, d in _users_all.items() if str(d.get("role", "")).strip().lower() in ("teacher", "assistant")]
            _parents_list = [(u, d) for u, d in _users_all.items() if str(d.get("role", "")).strip().lower() == "parent"]
            _owners_list = [(u, d) for u, d in _users_all.items() if str(d.get("role", "")).strip().lower() in ("owner", "admin")]

            _tab_t, _tab_p, _tab_o = st.tabs([
                _auth_bi(f"👩‍🏫 المعلمات والمساعدات ({len(_teachers_list)})", f"👩‍🏫 Teachers & Assistants ({len(_teachers_list)})"),
                _auth_bi(f"👨‍👩‍👧 أولياء الأمور ({len(_parents_list)})", f"👨‍👩‍👧 Parents ({len(_parents_list)})"),
                _auth_bi(f"👑 الإدارة ({len(_owners_list)})", f"👑 Owners ({len(_owners_list)})"),
            ])

            def _render_account_card(un: str, ud: dict, is_owner_tab: bool = False):
                _cur_role = str(ud.get("role", "teacher")).strip().lower()
                _cur_classes = [c for c in ud.get("classes", []) if c in config["classes"]]
                _label = f"{ud.get('name', un)}  |  @{un}  |  {ROLE_LABELS.get(_cur_role, _cur_role)}"
                with st.expander(_label, expanded=False):
                    with st.form(f"edit_acc_form_{un}", clear_on_submit=False):
                        _ec1, _ec2 = st.columns(2)
                        with _ec1:
                            _e_name = st.text_input(_auth_bi("الاسم الظاهر", "Display Name"), value=str(ud.get("name", un)), key=f"en_{un}")
                            _e_pass = st.text_input(_auth_bi("كلمة مرور جديدة (اختياري)", "New Password (optional)"), type="password", key=f"ep_{un}")
                        with _ec2:
                            if is_owner_tab:
                                _e_role = _cur_role
                                st.text_input(_auth_bi("نوع الحساب", "Account Role"), value="Owner", disabled=True, key=f"er_dis_{un}")
                            else:
                                _role_opts = ["teacher", "assistant", "parent"]
                                _r_idx = _role_opts.index(_cur_role) if _cur_role in _role_opts else 0
                                _e_role = st.selectbox(_auth_bi("نوع الحساب", "Account Role"), _role_opts, index=_r_idx, format_func=lambda r: ROLE_LABELS.get(r, r), key=f"er_{un}")
                            _ec_db = _load_db_children()
                            _ec_opts = [""] + [f"{ch.get('name', cid)} ({cid})" for cid, ch in _ec_db.items()]
                            _ec_map = {f"{ch.get('name', cid)} ({cid})": (cid, ch.get("name", cid)) for cid, ch in _ec_db.items()}
                            _ec_linked = ud.get("linked_children") or []
                            _ec_cur_name = str(ud.get("child_name", "")).strip()
                            _ec_default = ""
                            for _opt, (_cid, _cname) in _ec_map.items():
                                if _cid in _ec_linked or (_ec_cur_name and _cname.strip().lower() == _ec_cur_name.lower()):
                                    _ec_default = _opt
                                    break
                            _ec_idx = _ec_opts.index(_ec_default) if _ec_default in _ec_opts else 0
                            _e_child_sel = st.selectbox(
                                _auth_bi("اسم الطفل (لولي الأمر)", "Child Name (for Parent)"),
                                _ec_opts,
                                index=_ec_idx,
                                format_func=lambda x: _auth_bi("— بدون ربط —", "— None —") if x == "" else x,
                                key=f"ec_{un}",
                            )
                            _e_child = _ec_map[_e_child_sel][1] if _e_child_sel in _ec_map else _ec_cur_name
                            _e_linked_cids = [_ec_map[_e_child_sel][0]] if _e_child_sel in _ec_map else []

                        if is_owner_tab:
                            _e_classes = list(config["classes"])
                            st.caption(_auth_bi("صلاحية الوصول: جميع الفصول", "Access: All Classes"))
                        else:
                            _e_classes = st.multiselect(_auth_bi("الفصول المخصصة", "Assigned Classes"), config["classes"], default=_cur_classes, key=f"ecl_{un}")

                        _b1, _b2 = st.columns([3, 1])
                        with _b1:
                            _save_clicked = st.form_submit_button(_auth_bi("💾 حفظ التعديلات", "💾 Save Changes"), use_container_width=True)
                        with _b2:
                            _del_clicked = False if is_owner_tab else st.form_submit_button(_auth_bi("🗑️ حذف", "🗑️ Delete"), use_container_width=True)

                        if _save_clicked:
                            config["users"][un]["name"] = (_e_name or un).strip()
                            config["users"][un]["role"] = _e_role
                            config["users"][un]["classes"] = _e_classes if _e_classes else list(config["classes"][:1])
                            config["users"][un]["child_name"] = (_e_child or "").strip() if _e_role == "parent" else ""
                            config["users"][un]["linked_children"] = _e_linked_cids if _e_role == "parent" else []
                            if (_e_pass or "").strip():
                                config["users"][un]["password_hash"] = _hash_password(_e_pass.strip())
                            save_access_config(config)
                            st.success(_auth_bi(f"تم تحديث حساب '{un}' بنجاح.", f"Account '{un}' updated successfully."))
                            st.rerun()

                        if _del_clicked:
                            config["users"].pop(un, None)
                            save_access_config(config)
                            st.success(_auth_bi(f"تم حذف الحساب '{un}'.", f"Deleted account '{un}'."))
                            st.rerun()

            with _tab_t:
                if not _teachers_list:
                    st.info(_auth_bi("لا توجد حسابات معلمات أو مساعدات حالياً.", "No teacher or assistant accounts yet."))
                else:
                    for _un, _ud in _teachers_list:
                        _render_account_card(_un, _ud, is_owner_tab=False)

            with _tab_p:
                if not _parents_list:
                    st.info(_auth_bi("لا توجد حسابات أولياء أمور حالياً.", "No parent accounts yet."))
                else:
                    for _un, _ud in _parents_list:
                        _render_account_card(_un, _ud, is_owner_tab=False)

            with _tab_o:
                for _un, _ud in _owners_list:
                    _render_account_card(_un, _ud, is_owner_tab=True)

        apps = load_applications()
        if apps:
            with st.expander(f"New Applications ({len(apps)})"):
                for item in apps:
                    st.write(_auth_bi(f"- **{item.get('child_name') or item.get('name')}** | العمر: {item.get('age', '')} | الهاتف: {item.get('phone', '')}", f"- **{item.get('child_name') or item.get('name')}** | Age: {item.get('age', '')} | Phone: {item.get('phone', '')}"))

    derived_child = rec.get("child_name") or (_username_to_child_guess(username) if role == "parent" else "")
    return {
        "username": username,
        "role": role,
        "class_name": sel_cls,
        "child_name": derived_child,
        "linked_children": rec.get("linked_children", []),
    }
