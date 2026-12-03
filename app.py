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

def Save_uploads(files, prefix):
    saved_paths = []
    for f in (files or []):
        target.write_bytes(f.getbuffer())
        saved_paths.append(str(target))
    return saved_paths

def Load_db():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}

def Save_db(db):
    try:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        try:
            fallback = pathlib.Path(tempfile.gettempdir()) / "nursery_data.json"
            fallback.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

def Init_state():
    if "db" not in st.session_state:
        st.session_state.db = Load_db()
    st.session_state.db.setdefault("children", {})
    st.session_state.db.setdefault("reports", {})
    st.session_state.db.setdefault("media", {})
    st.session_state.db.setdefault("messages", [])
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
    "owner": ["👑 Nursery Owners (Children)", "👩‍🏫 Teachers Page", "👨‍👩‍👧 Parents Page", "📝 New Admission", "🆕 New Children Requests"],
    "teacher": ["👩‍🏫 Teachers Page"],
    "parent": ["👨‍👩‍👧 Parents Page"],
}
_allowed_pages = _role_pages.get(_role, ["👨‍👩‍👧 Parents Page"])
Page = st.sidebar.radio("Select Page", _allowed_pages, key="role_filtered_page_radio")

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
            cid = f"{cname.strip()}_{len(st.session_state.db['children'])+1}"
            st.session_state.db["children"][cid] = {"name": cname.strip(), "group": cgroup.strip(), "bottle_colors": [x.strip() for x in cbottles.split(",") if x.strip()], "lunchbox_colors": [x.strip() for x in clunch.split(",") if x.strip()]}
            Save_db(st.session_state.db)
            st.success(f"Added child: {cname.strip()}")
    st.divider()
    st.markdown("### Registered Children")
    for cid, info in st.session_state.db["children"].items():
        st.write(f"- **{info['name']}** | Class: {info.get('group') or '-'} | Bottles: {', '.join(info.get('bottle_colors', [])) or '-'} | Lunchbox: {', '.join(info.get('lunchbox_colors', [])) or '-'}")

elif Page == "👩‍🏫 Teachers Page":
    children = st.session_state.db["children"]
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
        st.subheader("4️⃣ Incident / Bump Note (Separate Section)")
        bump_note = st.text_area("Incident / Bump Note (If child got hurt or bumped)", placeholder="Example: Minor bump on forehead while playing; cold compress applied, child calm.")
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
            if bump_note.strip():
                rep_final += f"\n[Incident / Bump Note]\n- {bump_note.strip()}\n"
            st.session_state.db["reports"].setdefault(sel_cid, {})[rdate] = rep_final
            st.session_state.db["media"].setdefault(sel_cid, {})[rdate] = {"booklet_photos": saved_book_imgs, "activity_videos": saved_act_vids, "booklet_videos": saved_book_vids, "extra_photos": saved_extra_imgs}
            Save_db(st.session_state.db)
            st.success("Daily report, notes & media saved successfully!")

elif Page == "👨‍👩‍👧 Parents Page" and _role in ("parent", "owner"):
    fresh_db = Load_db()
    fresh_db.setdefault("children", {})
    fresh_db.setdefault("reports", {})
    fresh_db.setdefault("media", {})
    fresh_db.setdefault("messages", [])
    st.session_state.db = fresh_db

    children = fresh_db["children"]
    sel_cid = None
    if not children:
        st.info("No children registered yet.")
    else:
        typed_name = st.text_input(
            "Enter Your Child's Name",
            placeholder="Type the child's full name"
        ).strip()

        sel_cid = None
        if typed_name:
            q = typed_name.casefold()
            exact_matches = [
                cid for cid, info in children.items()
                if str(info.get("name", "")).strip().casefold() == q
            ]
            partial_matches = [
                cid for cid, info in children.items()
                if q in str(info.get("name", "")).strip().casefold()
            ]
            if len(exact_matches) == 1:
                sel_cid = exact_matches[0]
            elif len(exact_matches) > 1:
                sel_cid = st.selectbox(
                    "Multiple exact matches found — choose one",
                    exact_matches,
                    format_func=lambda k: f"{children[k].get('name', '')} ({children[k].get('group', '')})"
                )
            elif len(partial_matches) == 1:
                sel_cid = partial_matches[0]
            elif len(partial_matches) > 1:
                sel_cid = st.selectbox(
                    "Multiple matching names found — choose one",
                    partial_matches,
                    format_func=lambda k: f"{children[k].get('name', '')} ({children[k].get('group', '')})"
                )
            else:
                st.warning("No child found with that name. Please check the spelling.")
        else:
            st.info("Please enter your child's name above to view their report.")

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

            for p_img in media_info.get("booklet_photos", []) + media_info.get("extra_photos", []):
                if Path(p_img).exists():
                    st.image(p_img, caption=Path(p_img).name)
            for p_vid in media_info.get("activity_videos", []) + media_info.get("booklet_videos", []):
                if Path(p_vid).exists():
                    st.video(p_vid)
        else:
            st.info("No report recorded for this child on the selected date yet.")

        st.divider()
        st.subheader("💬 Messages with Teachers & Nursery Management")
        c_t1, c_t2 = st.columns(2)
        with c_t1:
            msg_to = st.selectbox("Send Message To", ["Teachers", "Nursery Management"], key="msg_to_sel")
            default_child_name = children[sel_cid]["name"] if children else ""
            msg_child = st.text_input("Child Name (Optional)", value=default_child_name, key="msg_child_in")
            with c_t2:
                msg_body = st.text_area("Your Message", placeholder="Write your question or note for teachers or nursery management...", key="msg_body_txt")
                if st.button("Send Message", key="send_msg_btn") and msg_body.strip():
                    fresh_db["messages"].append({
                    "to": "Nursery Management",
                    "requested_for": msg_to,
                    "child": msg_child.strip(),
                    "body": msg_body.strip(),
                    "forwarded_to_teachers": False
                    })
                    Save_db(fresh_db)
                    st.session_state.db = fresh_db
                    st.success("Message sent to Nursery Management first!")
                    for m in reversed(fresh_db.get("messages", [])):
                        ch_lbl = f" ({m['child']})" if m.get("child") else ""
                        st.write(f"- **Sent{ch_lbl}:** {m['body']}")
                        if m.get("reply"):
                            st.success(f"Nursery Reply: {m['reply']}")


                            if "Admission" in Page or "التقديم" in Page or "تسجيل" in Page:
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
            with act1:
                if st.button("📞 Mark as Contacted", key=f"contacted_btn_{_a_idx}"):
                    _up = Load_db()
                    _up["admissions"][_a_idx]["status"] = "✅ Contacted by Nursery"
                    Save_db(_up)
                    st.session_state.db = _up
                    st.rerun()
            with act2:
                                                                                                                                                                        if session_info.get("role") == "owner":
                                                                                                                                                                            _enroll_cls = st.selectbox("Assign Class", _cfg.get("classes", ["Class A"]), key=f"enroll_cls_511")
                                                                                                                                                                            if st.button("🎓 Enroll Child into Nursery", key=f"enroll_btn_{_a_idx}"):
                                                                                                                                                                                _up = Load_db()
                                                                                                                                                                                _up.setdefault("children", {})
                                                                                                                                                                                _new_cid = f"child_{len(_up['children']) + 1}_{_a_idx}"
                                                                                                                                                                                _up["children"][_new_cid] = {
                                                                                                                                                                                "name": _a.get("child_name", "New Child"),
                                                                                                                                                                                "age": _a.get("age", ""),
                                                                                                                                                                                "group": _enroll_cls,
                                                                                                                                                                                "bottle_colors": [],
                                                                                                                                                                                "lunchbox_colors": []
                                                                                                                                                                                }
                                                                                                                                                                                _up["admissions"][_a_idx]["status"] = "🎓 Enrolled in Nursery"
                                                                                                                                                                                Save_db(_up)
                                                                                                                                                                                st.session_state.db = _up
                                                                                                                                                                                st.success(f"{_a.get('child_name', 'Child')} added to active nursery children!")
                                                                                                                                                                                st.rerun()
                                                                                                                                                                                with act3:
                                                                                                                                                                                    if st.button("🗑️ Delete Request", key=f"del_adm_btn_{_a_idx}"):
                                                                                                                                                                                        _up = Load_db()
                                                                                                                                                                                        _up["admissions"].pop(_a_idx)
                                                                                                                                                                                        Save_db(_up)
                                                                                                                                                                                        st.session_state.db = _up
                                                                                                                                                                                        st.rerun()

                                                                                                                                                                                        st.divider()
                                                                                                                                                                                        _msg_db = Load_db()
                                                                                                                                                                                        _msg_db.setdefault("messages", [])
                                                                                                                                                                                        _msg_db.setdefault("children", {})

                                                                                                                                                                                        if "Parent" in Page or "ولي" in Page or "أولياء" in Page:
                                                                                                                                                                                            st.subheader("💬 Send Message to Nursery Management")
                                                                                                                                                                                            _ch_names = [v.get("name", "") for v in _msg_db["children"].values() if v.get("name")]
                                                                                                                                                                                            with st.form("parent_msg_form", clear_on_submit=True):
                                                                                                                                                                                                c1, c2 = st.columns(2)
                                                                                                                                                                                                with c1:
                                                                                                                                                                                                    _req_for = st.selectbox("Intended For (Routed via Management)", ["Nursery Management", "Teachers"])
                                                                                                                                                                                                    with c2:
                                                                                                                                                                                                        _child_sel = st.selectbox("Child Name", _ch_names) if _ch_names else st.text_input("Child Name")
                                                                                                                                                                                                        _body_txt = st.text_area("Message", placeholder="Write your message here...")
                                                                                                                                                                                                        _submitted = st.form_submit_button("📩 Send Message")
                                                                                                                                                                                                        if _submitted:
                                                                                                                                                                                                            if _body_txt.strip():
                                                                                                                                                                                                                _latest = Load_db()
                                                                                                                                                                                                                _latest.setdefault("messages", [])
                                                                                                                                                                                                                _latest["messages"].append({
                                                                                                                                                                                                                "to": "Nursery Management",
                                                                                                                                                                                                                "requested_for": _req_for,
                                                                                                                                                                                                                "child": str(_child_sel).strip(),
                                                                                                                                                                                                                "body": _body_txt.strip(),
                                                                                                                                                                                                                "forwarded_to_teachers": False,
                                                                                                                                                                                                                "reply": "",
                                                                                                                                                                                                                "teacher_reply": ""
                                                                                                                                                                                                                })
                                                                                                                                                                                                                Save_db(_latest)
                                                                                                                                                                                                                st.session_state.db = _latest
                                                                                                                                                                                                                st.success("✅ Message sent to Nursery Management!")
                                                                                                                                                                                                                st.rerun()
                                                                                                                                                                                                            else:
                                                                                                                                                                                                                st.warning("Please write a message first.")

                                                                                                                                                                                                                st.markdown("**📜 Sent Messages & Replies**")
                                                                                                                                                                                                                _curr_msgs = Load_db().get("messages", [])
                                                                                                                                                                                                                if not _curr_msgs:
                                                                                                                                                                                                                    st.caption("No messages sent yet.")
                                                                                                                                                                                                                else:
                                                                                                                                                                                                                    for _m in reversed(_curr_msgs):
                                                                                                                                                                                                                        _ch_tag = f" ({_m['child']})" if _m.get("child") else ""
                                                                                                                                                                                                                        _status = "Forwarded to Teachers" if _m.get("forwarded_to_teachers") else "Received by Management"
                                                                                                                                                                                                                        with st.container(border=True):
                                                                                                                                                                                                                            st.markdown(f"**Message{_ch_tag}** — *{_status}*")
                                                                                                                                                                                                                            st.write(_m.get("body", ""))
                                                                                                                                                                                                                            if _m.get("reply"):
                                                                                                                                                                                                                                st.success(f"Nursery Reply: {_m['reply']}")
                                                                                                                                                                                                                                if _m.get("teacher_reply"):
                                                                                                                                                                                                                                    st.info(f"Teacher Note: {_m['teacher_reply']}")
                                                                                                                                                                                                                                    if _m.get("teacher_reply"):
                                                                                                                                                                                                                                        st.info(f"Teacher Reply: {_m['teacher_reply']}")

                                                                                                                                                                                                                                    elif "Owner" in Page or "Management" in Page or "أصحاب" in Page or "الإدارة" in Page:
                                                                                                                                                                                                                                        st.subheader("📥 Nursery Management Inbox")
                                                                                                                                                                                                                                        _all_m = _msg_db["messages"]
                                                                                                                                                                                                                                        if not _all_m:
                                                                                                                                                                                                                                            st.info("No messages received by Nursery Management yet.")
                                                                                                                                                                                                                                        else:
                                                                                                                                                                                                                                            for _idx in range(len(_all_m) - 1, -1, -1):
                                                                                                                                                                                                                                                _m = _all_m[_idx]
                                                                                                                                                                                                                                                _ch_tag = f" [{_m['child']}]" if _m.get("child") else ""
                                                                                                                                                                                                                                                _fwd_tag = " | ✅ Forwarded to Teachers" if _m.get("forwarded_to_teachers") else ""
                                                                                                                                                                                                                                                with st.container(border=True):
                                                                                                                                                                                                                                                    st.markdown(f"**Parent Message{_ch_tag}**{_fwd_tag}")
                                                                                                                                                                                                                                                    st.write(_m.get("body", ""))
                                                                                                                                                                                                                                                    if _m.get("reply"):
                                                                                                                                                                                                                                                        st.caption(f"Current Reply to Parent: {_m['reply']}")
                                                                                                                                                                                                                                                        if _m.get("teacher_reply"):
                                                                                                                                                                                                                                                            st.info(f"Teacher Reply: {_m['teacher_reply']}")

                                                                                                                                                                                                                                                            if not _m.get("forwarded_to_teachers"):
                                                                                                                                                                                                                                                                if st.button("➡️ Forward to Teachers", key=f"single_fwd_{_idx}"):
                                                                                                                                                                                                                                                                    _up = Load_db()
                                                                                                                                                                                                                                                                    _up["messages"][_idx]["forwarded_to_teachers"] = True
                                                                                                                                                                                                                                                                    Save_db(_up)
                                                                                                                                                                                                                                                                    st.session_state.db = _up
                                                                                                                                                                                                                                                                    st.rerun()

                                                                                                                                                                                                                                                                    _rep_txt = st.text_input(
                                                                                                                                                                                                                                                                    "Reply to Parent",
                                                                                                                                                                                                                                                                    value=_m.get("reply", ""),
                                                                                                                                                                                                                                                                    placeholder="Write nursery reply to parent...",
                                                                                                                                                                                                                                                                    key=f"parent_reply_in_{_idx}"
                                                                                                                                                                                                                                                                    )
                                                                                                                                                                                                                                                                    if st.button("💬 Send Reply to Parent", key=f"parent_reply_btn_{_idx}"):
                                                                                                                                                                                                                                                                        _up = Load_db()
                                                                                                                                                                                                                                                                        _up["messages"][_idx]["reply"] = _rep_txt.strip()
                                                                                                                                                                                                                                                                        Save_db(_up)
                                                                                                                                                                                                                                                                        st.session_state.db = _up
                                                                                                                                                                                                                                                                        st.success("Reply sent to parent!")
                                                                                                                                                                                                                                                                        st.rerun()

                                                                                                                                                                                                                                                                    elif "Teacher" in Page or "المدرسين" in Page:
                                                                                                                                                                                                                                                                        st.subheader("📥 Inbox: Forwarded Messages")
                                                                                                                                                                                                                                                                        _all_m = _msg_db["messages"]
                                                                                                                                                                                                                                                                        _fwd_list = [(i, m) for i, m in enumerate(_all_m) if m.get("forwarded_to_teachers")]
                                                                                                                                                                                                                                                                        if not _fwd_list:
                                                                                                                                                                                                                                                                            st.info("No forwarded messages yet.")
                                                                                                                                                                                                                                                                        else:
                                                                                                                                                                                                                                                                            for _idx, _m in reversed(_fwd_list):
                                                                                                                                                                                                                                                                                _ch_tag = f" [{_m['child']}]" if _m.get("child") else ""
                                                                                                                                                                                                                                                                                with st.container(border=True):
                                                                                                                                                                                                                                                                                    st.markdown(f"**Forwarded Message{_ch_tag}:**")
                                                                                                                                                                                                                                                                                    st.write(_m.get("body", ""))
                                                                                                                                                                                                                                                                                    if _m.get("reply"):
                                                                                                                                                                                                                                                                                        st.caption(f"Nursery Reply: {_m['reply']}")
                                                                                                                                                                                                                                                                                        _trep_val = st.text_input("Teacher Note", value=_m.get("teacher_reply", ""), key=f"t_note_{_idx}")
                                                                                                                                                                                                                                                                                        if st.button("💾 Save Teacher Note", key=f"t_note_btn_{_idx}"):
                                                                                                                                                                                                                                                                                            _up = Load_db()
                                                                                                                                                                                                                                                                                            _up["messages"][_idx]["teacher_reply"] = _trep_val.strip()
                                                                                                                                                                                                                                                                                            Save_db(_up)
                                                                                                                                                                                                                                                                                            st.session_state.db = _up
                                                                                                                                                                                                                                                                                            st.rerun()


                                                                                                                                                                                                                                                                                            active_class = session_info["class_name"]
                                                                                                                                                                                                                                                                                            st.caption(f"الكلاس الحالي: {active_class}")

                                                                                                                                                                                                                                                                                            st.caption(f"الصفة: {session_info['role']} | الكلاس: {active_class}")

