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
from models import Activitylog, Bookletlog, Circletimelog, Meallog, Monthlyhighlightslog, Dailyreport, ChildRegistry

PARENT_FOOD_NOTE = "Note: No sweets or fruits are served during breakfast; they are served in snacks after lunch."
st.set_page_config(page_title="Nursery Trial App", layout="wide")
from auth_access import load_access_config, render_access_sidebar_and_admin, require_login
_cfg = load_access_config()
_u = require_login(_cfg)
if not _u:
    with st.sidebar:
        _pg_ok = bool(st.secrets.get("DATABASE_URL", "")) if hasattr(st, "secrets") else False
        if _pg_ok:
            if st.session_state.get("db_last_error"):
                st.error(st.session_state["db_last_error"])
            else:
                st.caption("PG Status: Connected via DATABASE_URL")
        else:
            st.warning("PG Status: DATABASE_URL missing (using local/temp fallback)")
    st.stop()
session_info = render_access_sidebar_and_admin(_cfg, _u)
active_class = session_info["class_name"]
_role = session_info.get("role", "teacher")

st.markdown("<link rel=\"manifest\" href=\"manifest.json\"><meta name=\"theme-color\" content=\"#ff4b4b\">", unsafe_allow_html=True)
if "sw_registered" not in st.session_state:
    st.session_state.sw_registered = True
    st.iframe("<script>if ('serviceWorker' in navigator) { navigator.serviceWorker.getRegistrations().then(regs => regs.forEach(r => r.update())); }</script>", height=1)

st.title("🏫 Nursery Trial App")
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

from db_store import Save_uploads, _get_pg_url, _cached_pg_conn, _get_pg_conn, _get_sqlite_conn, _cached_pg_read, Load_db, Save_db

def Init_state():
    if "db" not in st.session_state:
        st.session_state.db = Load_db()
    st.session_state.db.setdefault("children", {})
    st.session_state.db.setdefault("reports", {})
    st.session_state.db.setdefault("media", {})
    if "child_reports" not in st.session_state:
        st.session_state.child_reports = {}

def Get_child_bundle(cid):
    if cid not in st.session_state.child_reports:
        al, bl, cl, ml, mhl = Activitylog(), Bookletlog(), Circletimelog(), Meallog(), Monthlyhighlightslog()
        ch = st.session_state.db["children"].get(cid, {})
        ml.Setitemsinfo(Bottlecolors=ch.get("bottle_colors"), Lunchboxcolor=ch.get("lunchbox_colors"))
        dr = Dailyreport(al, bl, cl, ml, mhl)
        st.session_state.child_reports[cid] = (al, bl, cl, ml, mhl, dr)
    return st.session_state.child_reports[cid]

Init_state()
_role_pages = {
    "owner": ["👑 Nursery Owners (Children)", "👩‍🏫 Teachers Page", "🆕 New Children Requests"],
    "teacher": ["👩‍🏫 Teachers Page"],
    "assistant": ["👩‍🏫 Teachers Page"],
    "parent": ["👨‍👩‍👧 Parents Page"],
}
_allowed_pages = _role_pages.get(_role, ["👨‍👩‍👧 Parents Page"])
if "ui_lang" not in st.session_state:
    st.session_state.ui_lang = "English"
ui_lang = st.sidebar.radio("🌐 Language / اللغة", ["English", "العربية"], index=0 if st.session_state.ui_lang == "English" else 1, key="ui_lang_radio")
st.session_state.ui_lang = ui_lang
_is_ar = (ui_lang == "العربية")
Page = st.sidebar.radio("Select Page / اختر الصفحة", _allowed_pages, key="role_filtered_page_radio")

if Page == "👑 Nursery Owners (Children)":
    st.subheader("Add & Manage Children")
    with st.form("add_child_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            cname = st.text_input("Child Name", placeholder="Adam Ahmed")
            cgroup = st.text_input("Class / Group", placeholder="KG1 - A")
        with c2:
            cbottles = st.text_input("Bottle Colors (comma-separated)", placeholder="Blue, Pink")
            clunch = st.text_input("Lunchbox Color(s) (comma-separated)", placeholder="Green")
        if st.form_submit_button("Add Child") and cname.strip():
            _latest_db = Load_db()
            _latest_db.setdefault("children", {})
            cid = f"{cname.strip()}_{len(_latest_db['children'])+1}"
            _latest_db["children"][cid] = {"name": cname.strip(), "group": cgroup.strip(), "bottle_colors": [x.strip() for x in cbottles.split(",") if x.strip()], "lunchbox_colors": [x.strip() for x in clunch.split(",") if x.strip()]}
            Save_db(_latest_db)
            st.session_state.db = _latest_db
            st.success(f"Added child: {cname.strip()}")
            st.rerun()
    st.divider()
    st.markdown("### Registered Children")
    _mgr_db = Load_db()
    _mgr_db.setdefault("children", {})
    for cid, info in list(_mgr_db["children"].items()):
        with st.container(border=True):
            st.markdown(f"**{info.get('name', cid)}** — Class: `{info.get('group') or '-'}`")
            ec1, ec2, ec3 = st.columns(3)
            with ec1:
                upd_name = st.text_input("Child Name", value=info.get("name", ""), key=f"ch_name_{cid}")
            with ec2:
                upd_grp = st.text_input("Class / Group", value=info.get("group", ""), key=f"ch_grp_{cid}")
            with ec3:
                upd_bot = st.text_input("Bottles", value=", ".join(info.get("bottle_colors", [])), key=f"ch_bot_{cid}")
            upd_lun = st.text_input("Lunchboxes", value=", ".join(info.get("lunchbox_colors", [])), key=f"ch_lun_{cid}")
            b_save, b_del = st.columns(2)
            with b_save:
                if st.button("Save Child", key=f"save_ch_{cid}"):
                    _cur_db = Load_db()
                    _cur_db.setdefault("children", {})
                    if cid in _cur_db["children"]:
                        _cur_db["children"][cid]["name"] = upd_name.strip() or info.get("name", cid)
                        _cur_db["children"][cid]["group"] = upd_grp.strip()
                        _cur_db["children"][cid]["bottle_colors"] = [x.strip() for x in upd_bot.split(",") if x.strip()]
                        _cur_db["children"][cid]["lunchbox_colors"] = [x.strip() for x in upd_lun.split(",") if x.strip()]
                        Save_db(_cur_db)
                        st.session_state.db = _cur_db
                        st.success("Child updated.")
                        st.rerun()
            with b_del:
                if st.button("Delete Child", key=f"del_ch_{cid}"):
                    _cur_db = Load_db()
                    _cur_db.setdefault("children", {}).pop(cid, None)
                    Save_db(_cur_db)
                    st.session_state.db = _cur_db
                    st.success("Child deleted.")
                    st.rerun()

elif Page == "👩‍🏫 Teachers Page":
    _all_ch = st.session_state.db["children"]
    if str(_role).strip().lower() in ("teacher", "assistant") and active_class:
        children = {k: v for k, v in _all_ch.items() if str(v.get("group", "")).strip().lower() == str(active_class).strip().lower()} or _all_ch
    else:
        children = _all_ch
    if not children:
        st.warning("Please add a child first from the Nursery Owners page.")
    else:
        cids = list(children.keys())
        sel_cid = st.selectbox("Select Child", cids, format_func=lambda k: f"{children[k]['name']} ({children[k].get('group','')})")
        picked = st.date_input("Report Date")
        rdate, mkey = picked.strftime("%Y-%m-%d"), picked.strftime("%Y-%m")
        is_mon, is_tue = (picked.weekday() == 0), (picked.weekday() == 1)
        al, bl, cl, ml, mhl, dr = Get_child_bundle(sel_cid)
        st.subheader("1️⃣ Activities, Games & Booklets")
        a1, a2 = st.columns(2)
        with a1:
            act_name = st.text_input("Activity / Game Name", placeholder="Painting / Play Dough")
            act_cat = st.selectbox("Activity Category", getattr(Activitylog, "VALIDCATEGORIES", ["Art","Music","Play","Sensory","Motor","PE"]))
            act_done = st.checkbox("Activity / Game Completed", value=True)
            act_videos = st.file_uploader("Upload Activity / Games Videos", type=["mp4","mov","avi","webm"], accept_multiple_files=True, key="act_vid")
            pe_name, pe_done = "", True
            if is_tue:
                pe_name = st.text_input("PE Activity (Tuesday only)", placeholder="Running & Balance")
                pe_done = st.checkbox("PE Completed", value=True)
        with a2:
            b_type = st.text_input("Booklet Type Solved", placeholder="Phonics / Math / Coloring")
            b_pages = st.number_input("Pages Solved", min_value=1, value=2)
            b_done = st.checkbox("Booklet Part Completed", value=True)
            book_photos = st.file_uploader("Upload Child Booklet Photos", type=["png","jpg","jpeg","webp"], accept_multiple_files=True, key="book_img")
            book_videos = st.file_uploader("Upload Booklet Videos", type=["mp4","mov","avi","webm"], accept_multiple_files=True, key="book_vid")
        st.divider()
        st.subheader("2️⃣ Circle Time (Quran - Arabic - English" + (" - French (Monday Only)" if is_mon else "") + ")")
        s1, s2 = st.columns(2)
        with s1:
            q_top = st.text_input("📖 Quran (Daily)", placeholder="Surah Al-Fatihah")
            q_part = st.checkbox("Participated in Quran", value=True, key="t_qp")
            ar_top = st.text_input("🔤 Arabic", placeholder="Letter Baa")
            ar_part = st.checkbox("Participated in Arabic", value=True, key="t_ap")
        with s2:
            en_top = st.text_input("🔡 English", placeholder="Letter B")
            en_part = st.checkbox("Participated in English", value=True, key="t_ep")
            fr_top, fr_part = "", True
            fr_top, fr_part = (st.text_input("🇫🇷 French (Monday only)", placeholder="Bonjour"), st.checkbox("Participated in French", value=True, key="t_fp")) if is_mon else ("", False)
        c_notes = st.text_input("Circle Time Notes", placeholder="Teacher notes on participation or pronunciation")
        st.divider()
        st.subheader("3️⃣ Meals (Breakfast, Lunch & Snack), Items & Extra Photo")
        st.info(PARENT_FOOD_NOTE)
        m1, m2 = st.columns(2)
        with m1:
            b_cols = st.text_input("Bottle Colors", value=", ".join(children[sel_cid].get("bottle_colors", [])))
        with m2:
            l_cols = st.text_input("Lunchbox Colors", value=", ".join(children[sel_cid].get("lunchbox_colors", [])))

        meal_inputs = {}
        for p_name in ["Breakfast", "Lunch", "Snack"]:
            st.markdown(f"**🍽️ {p_name} — Lunchbox Allocation & Nursery Food**")
            p_choice = st.radio(
                f"{p_name} Eating Mode",
                ["Lunchbox & Nursery (Custom)", "Lunchbox only (Did not eat nursery food)", "Nursery only (Did not eat lunchbox)"],
                horizontal=True,
                key=f"mode_{p_name}"
            )
            c_hb, c_hs, c_nb, c_ns = st.columns(4)
            with c_hb:
                hb_food = st.text_input(f"{p_name} Lunchbox Items", placeholder="What goes in this meal", key=f"hb_{p_name}")
            with c_hs:
                default_hs = "Finished all" if p_choice != "Nursery only (Did not eat lunchbox)" else "Did not eat from lunchbox"
                hs_stat = st.text_input(f"{p_name} Lunchbox Status", value=default_hs, key=f"hs_{p_name}")
            with c_nb:
                nb_food = st.text_input(f"{p_name} Nursery Food", placeholder="Nursery meal item", key=f"nb_{p_name}")
            with c_ns:
                default_ns = "Ate half" if p_choice != "Lunchbox only (Did not eat nursery food)" else "Did not eat nursery food"
                ns_stat = st.text_input(f"{p_name} Nursery Status", value=default_ns, key=f"ns_{p_name}")
            meal_inputs[p_name] = (p_choice, hb_food, hs_stat, nb_food, ns_stat)

        extra_photos = st.file_uploader("Upload Extra Photo (Meal / General)", type=["png","jpg","jpeg","webp"], accept_multiple_files=True, key="extra_img")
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
        bump_photos = st.file_uploader("Upload Incident / Bump Photo (Optional)", type=["png","jpg","jpeg","webp"], accept_multiple_files=True, key=f"incident_bump_photo_{sel_cid}_{rdate}")
        st.divider()
        st.subheader(f"5️⃣ New This Month ({mkey})")
        mh1, mh2 = st.columns(2)
        with mh1:
            m_item = st.text_input("New Monthly Item", placeholder="Color recognition / Scissor skills")
        with mh2:
            m_notes = st.text_input("Monthly Note", placeholder="Practicing daily in class")
        if st.button("Save Daily Report", type="primary"):
            saved_act_vids = Save_uploads(act_videos, f"{sel_cid}_{rdate}_act_vid")
            saved_book_imgs = Save_uploads(book_photos, f"{sel_cid}_{rdate}_book_img")
            saved_book_vids = Save_uploads(book_videos, f"{sel_cid}_{rdate}_book_vid")
            saved_extra_imgs = Save_uploads(extra_photos, f"{sel_cid}_{rdate}_extra_img")
            saved_bump_imgs = Save_uploads(bump_photos, f"{sel_cid}_{rdate}_bump_img")
            saved_bump_imgs = Save_uploads(bump_photos, f"{sel_cid}_{rdate}_bump_img")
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
            _latest_db.setdefault("media", {}).setdefault(sel_cid, {})[rdate] = {"booklet_photos": saved_book_imgs, "activity_videos": saved_act_vids, "booklet_videos": saved_book_vids, "extra_photos": saved_extra_imgs, "bump_photos": saved_bump_imgs}
            Save_db(_latest_db)
            st.session_state.db = _latest_db
            st.success("Daily report, notes & media saved successfully!")
            st.rerun()

elif Page == "👨‍👩‍👧 Parents Page" and str(_role).strip().lower() == "parent":
    fresh_db = Load_db()
    fresh_db.setdefault("children", {})
    fresh_db.setdefault("reports", {})
    fresh_db.setdefault("media", {})
    st.session_state.db = fresh_db

    _pch = fresh_db["children"]
    _ac = str(session_info.get("child_name") or session_info.get("username", "")).replace("_", " ").strip().lower()
    children = ({k: v for k, v in _pch.items() if _ac in str(v.get("name", "")).strip().lower() or str(v.get("name", "")).strip().lower() in _ac} if _ac else _pch) or _pch
    sel_cid = None
    if not children:
        st.info("No children registered yet.")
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
        st.info(PARENT_FOOD_NOTE)

        child_reports = fresh_db.get("reports", {}).get(sel_cid, {})
        rep_text = child_reports.get(rdate)

        if not rep_text and child_reports:
            latest_date = sorted(child_reports.keys())[-1]
            st.warning(f"No report for {rdate}. Showing latest saved report for this child ({latest_date}):")
            rep_text = child_reports[latest_date]
            rdate = latest_date

        media_info = fresh_db.get("media", {}).get(sel_cid, {}).get(rdate, {})

        if rep_text:
            st.subheader(f"📋 Daily Report — {children[sel_cid]['name']} ({rdate})")

            # Split sections cleanly so text appears directly in the page
            lines = rep_text.splitlines()
            sections = {}
            cur_sec = "Overview"
            sections[cur_sec] = []
            for ln in lines:
                s = ln.strip()
                if s.startswith("[") and s.endswith("]"):
                    cur_sec = s[1:-1]
                    sections.setdefault(cur_sec, [])
                elif s.startswith("===") and s.endswith("==="):
                    continue
                elif s:
                    sections[cur_sec].append(s)

            for sec_title, sec_lines in sections.items():
                if sec_title == "Overview" and not sec_lines:
                    continue
                with st.container(border=True):
                    st.markdown(f"**{sec_title}**")
                    for item_ln in sec_lines:
                        st.markdown(item_ln if item_ln.startswith("-") else f"- {item_ln}")

            st.download_button(
                "⬇️ Download Copy (.txt)",
                data=rep_text,
                file_name=f"{children[sel_cid]['name']}_{rdate}.txt",
                mime="text/plain"
            )

            for p_img in media_info.get("bump_photos", []):
                if Path(p_img).exists():
                    st.image(p_img, caption=f"Incident / Bump Photo — {Path(p_img).name}")
            for p_img in media_info.get("bump_photos", []):
                if Path(p_img).exists():
                    st.image(p_img, caption=f"Incident / Bump Photo — {Path(p_img).name}")
            for p_img in media_info.get("booklet_photos", []) + media_info.get("extra_photos", []):
                if Path(p_img).exists():
                    st.image(p_img, caption=Path(p_img).name)
            for p_vid in media_info.get("activity_videos", []) + media_info.get("booklet_videos", []):
                if Path(p_vid).exists():
                    st.video(p_vid)
        else:
            st.info("No report recorded for this child on the selected date yet.")

if "New Children Requests" in Page or "الاطفال الجداد" in Page:
    st.header("🆕 New Children Admission Requests")
    st.caption("All submitted applications from new parents appear here with uploaded documents and contact details.")

    _req_db = Load_db()
    _req_db.setdefault("admissions", [])
    _req_db.setdefault("children", {})
    _adm_list = _req_db["admissions"]

    if not _adm_list:
        st.info("No new child admission requests yet.")
    else:
        for _a_idx in range(len(_adm_list) - 1, -1, -1):
            _a = _adm_list[_a_idx]
            _status_now = _a.get("status", "Pending Contact (Working Days 9 AM - 4 PM)")
            with st.container(border=True):
                st.markdown(f"### 👶 {_a.get('child_name', 'Unnamed Child')} — *{_status_now}*")
                col_i1, col_i2 = st.columns(2)
                with col_i1:
                    st.write(f"- **Age:** {_a.get('age', '')}")
                    st.write(f"- **Phone Number:** {_a.get('phone', '')}")
                    st.write(f"- **Home Address:** {_a.get('address', '')}")
                    with col_i2:
                        st.write(f"- **Bus Needed:** {_a.get('bus_needed', '')}")
                        st.write(f"- **Pick-up Time:** {_a.get('pickup_time', '')}")
                        st.write("- **Contact Hours:** Working days, 9:00 AM - 4:00 PM")

                        if _a.get("notes"):
                            st.write(f"- **Parent Notes:** {_a.get('notes')}")

                            st.markdown("**📎 Uploaded Documents:**")
                            doc_cols = st.columns(4)
                            doc_specs = [
                            ("birth_cert", "Birth Certificate"),
                            ("father_id", "Father ID"),
                            ("mother_id", "Mother ID"),
                            ("death_cert", "Death Certificate"),
                            ]
                            for d_i, (_doc_key, _doc_lbl) in enumerate(doc_specs):
                                with doc_cols[d_i]:
                                    st.markdown(f"**{_doc_lbl}**")
                                    files_for_doc = _a.get(_doc_key, [])
                                    if not files_for_doc:
                                        st.caption("Not provided")
                                        for _fp in files_for_doc:
                                            if Path(_fp).exists():
                                                if _fp.lower().endswith(".pdf"):
                                                    with open(_fp, "rb") as _fpdf:
                                                        st.download_button(
                                                        f"📄 Download {Path(_fp).name}",
                                                        data=_fpdf.read(),
                                                        file_name=Path(_fp).name,
                                                        key=f"dl_{d_i}_{_a_idx}_{Path(_fp).name}"
                                                        )
                                                else:
                                                    st.image(_fp, caption=Path(_fp).name)

                                            st.divider()
                                            act1, act2, act3 = st.columns(3)

elif "Admission" in Page or "التقديم" in Page or "تسجيل" in Page:
    st.header("📝 New Child Admission Application")
    st.info("📞 Applications are reviewed during working days from **9:00 AM to 4:00 PM**. Please complete all required fields below.")

    _adm_db = Load_db()
    _adm_db.setdefault("admissions", [])
    Path("uploads/admissions").mkdir(parents=True, exist_ok=True)

    with st.form("new_admission_form", clear_on_submit=False):
        st.subheader("1️⃣ Child & Parent Information (Required)")
        c1, c2 = st.columns(2)
        with c1:
            child_full_name = st.text_input("Child Full Name *", placeholder="Enter child's full name")
            child_age = st.text_input("Child Age *", placeholder="e.g., 2 years and 4 months")
            address_area = st.text_input("Home Address / Area *", placeholder="Neighborhood, street, building")
            with c2:
                phone_number = st.text_input("Phone Number *", placeholder="e.g., 010xxxxxxxx")
                bus_needed = st.selectbox("Bus Service Needed? *", ["No", "Yes - One Way", "Yes - Round Trip"])
                pickup_time = st.text_input("Preferred Pick-up Time from Nursery *", placeholder="e.g., 2:00 PM - 2:30 PM")

                st.subheader("2️⃣ Required Documents (Photos / Scans)")
                st.caption("Upload clear photos or scans of the required documents below.")
                d1, d2 = st.columns(2)
                with d1:
                    birth_cert_files = st.file_uploader(
                    "Child Birth Certificate *",
                    type=["png", "jpg", "jpeg", "webp", "pdf"],
                    accept_multiple_files=True,
                    key="adm_birth_cert"
                    )
                    father_id_files = st.file_uploader(
                    "Father National ID Photo *",
                    type=["png", "jpg", "jpeg", "webp", "pdf"],
                    accept_multiple_files=True,
                    key="adm_father_id"
                    )
                    with d2:
                        mother_id_files = st.file_uploader(
                        "Mother National ID Photo *",
                        type=["png", "jpg", "jpeg", "webp", "pdf"],
                        accept_multiple_files=True,
                        key="adm_mother_id"
                        )
                        death_cert_files = st.file_uploader(
                        "Death Certificate (If Father or Mother is Deceased)",
                        type=["png", "jpg", "jpeg", "webp", "pdf"],
                        accept_multiple_files=True,
                        key="adm_death_cert"
                        )

                        notes_adm = st.text_area("Additional Notes (Optional)", placeholder="Any allergies, medical notes, or extra details...")
                        submitted_adm = st.form_submit_button("✅ Submit Admission Request")

                        if submitted_adm:
                            missing = []
                            if not child_full_name.strip():
                                missing.append("Child Full Name")
                                if not child_age.strip():
                                    missing.append("Child Age")
                                    if not address_area.strip():
                                        missing.append("Home Address / Area")
                                        if not phone_number.strip():
                                            missing.append("Phone Number")
                                            if not pickup_time.strip():
                                                missing.append("Preferred Pick-up Time")
                                                if not birth_cert_files:
                                                    missing.append("Child Birth Certificate")
                                                    if not father_id_files:
                                                        missing.append("Father National ID Photo")
                                                        if not mother_id_files:
                                                            missing.append("Mother National ID Photo")

                                                            if missing:
                                                                st.error("Please complete all required fields before submitting: " + ", ".join(missing))
                                                            else:
                                                                def _save_adm_uploads(up_list, prefix):
                                                                    saved_paths = []
                                                                    for idx_f, uf in enumerate(up_list):
                                                                        safe_child = re.sub(r'[^A-Za-z0-9_-]+', '_', child_full_name.strip())
                                                                        out_p = Path("uploads/admissions") / f"{safe_child}_{prefix}_{idx_f}_{uf.name}"
                                                                        out_p.write_bytes(uf.getbuffer())
                                                                        saved_paths.append(str(out_p))
                                                                        return saved_paths

                                                                        record = {
                                                                        "child_name": child_full_name.strip(),
                                                                        "age": child_age.strip(),
                                                                        "address": address_area.strip(),
                                                                        "bus_needed": bus_needed,
                                                                        "pickup_time": pickup_time.strip(),
                                                                        "phone": phone_number.strip(),
                                                                        "notes": notes_adm.strip(),
                                                                        "birth_cert": _save_adm_uploads(birth_cert_files, "birth"),
                                                                        "father_id": _save_adm_uploads(father_id_files, "father_id"),
                                                                        "mother_id": _save_adm_uploads(mother_id_files, "mother_id"),
                                                                        "death_cert": _save_adm_uploads(death_cert_files, "death_cert") if death_cert_files else [],
                                                                        "status": "Pending Contact (Working Days 9 AM - 4 PM)"
                                                                        }

                                                                        _latest_adm = Load_db()
                                                                        _latest_adm.setdefault("admissions", [])
                                                                        _latest_adm["admissions"].append(record)
                                                                        Save_db(_latest_adm)
                                                                        st.session_state.db = _latest_adm
                                                                        st.success(
                                                                        f"🎉 Application received for **{child_full_name.strip()}**! "
                                                                        f"We will contact **{phone_number.strip()}** during working days from **9:00 AM to 4:00 PM**."
                                                                        )



