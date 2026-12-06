import sys
import os
import streamlit as st

# MUST BE THE VERY FIRST STREAMLIT COMMAND
st.set_page_config(page_title="Lagviora Academy LMS", page_icon="🎓", layout="wide")

# Add subfolder to Python path
SUBFOLDER = os.path.join(os.path.dirname(__file__), "Python Using LMS Portal GUI")
if os.path.exists(SUBFOLDER) and SUBFOLDER not in sys.path:
    sys.path.insert(0, SUBFOLDER)

import random
import string
import csv
import io
from datetime import datetime

try:
    import database as db
    import mail_service as mailer
except Exception as e:
    st.error(f"Database/Mail Import Error: {e}")
    st.stop()

# Safe Certificate Import (Works even if Pillow is missing)
try:
    from certificate_gen import generate_certificate_file
    HAS_PIL = True
except Exception:
    HAS_PIL = False

db.init_db()
os.makedirs("academy_storage", exist_ok=True)

st.markdown("""
    <style>
    .stButton>button { background-color: #4CAF50; color: white; font-weight: bold; border-radius: 6px; border: none; }
    .stButton>button:hover { background-color: #388E3C; color: white; }
    .main-header { background-color: #1b5e20; padding: 15px 25px; border-radius: 8px; color: white; margin-bottom: 20px; }
    </style>
""", unsafe_allow_html=True)

if "user" not in st.session_state:
    st.session_state.user = None
if "otp" not in st.session_state:
    st.session_state.otp = None
if "pending_user" not in st.session_state:
    st.session_state.pending_user = None


def logout():
    st.session_state.user = None
    st.session_state.otp = None
    st.session_state.pending_user = None
    st.rerun()


if st.session_state.user is None:
    used, total = db.get_lms_capacity()
    st.markdown(f"""
        <div class="main-header">
            <h2 style="margin:0;">🎓 Lagviora Academy LMS</h2>
            <p style="margin:5px 0 0 0;">Active Capacity: <b>{used} / {total}</b> Users</p>
        </div>
    """, unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔐 Sign In & OTP Login", "📝 Request New Access"])

    with tab1:
        col1, col2 = st.columns([1, 1])
        with col1:
            role = st.selectbox("Select Role", ["student", "trainer", "admin"])
            uid = st.text_input("User ID / Email")
            pwd = st.text_input("Password (Assigned by Admin)", type="password")
            phone = st.text_input("Registered Mobile Number (10 Digits)", max_chars=10)

            if st.button("Verify Credentials & Send OTP"):
                if not uid or not pwd or len(phone) != 10 or not phone.isdigit():
                    st.error("Please enter valid User ID, Password, and 10-digit Mobile Number.")
                else:
                    ok, res = db.authenticate_user(role, uid.strip(), pwd.strip(), phone.strip())
                    if ok:
                        st.session_state.pending_user = res
                        st.session_state.otp = str(random.randint(100000, 999999))
                        mailer.send_otp_email(res["email"], res["name"], st.session_state.otp)
                        st.success(f"OTP Sent to +91-{phone} & Email! (Demo OTP: {st.session_state.otp})")
                    else:
                        st.error(res)

        with col2:
            if st.session_state.pending_user:
                st.info("Step 2: Enter the 6-digit OTP to enter your dashboard.")
                entered_otp = st.text_input("Enter 6-Digit OTP", max_chars=6)
                if st.button("Verify OTP & Login"):
                    if entered_otp.strip() == st.session_state.otp:
                        st.session_state.user = st.session_state.pending_user
                        st.session_state.pending_user = None
                        st.session_state.otp = None
                        st.rerun()
                    else:
                        st.error("Invalid OTP. Please try again.")

    with tab2:
        r_name = st.text_input("Full Name")
        r_email = st.text_input("Email Address")
        r_phone = st.text_input("Mobile Number (10 Digits)", max_chars=10)
        r_role = st.selectbox("Apply As", ["student", "trainer"])
        if st.button("Submit Access Request"):
            if not r_name or "@" not in r_email or len(r_phone) != 10:
                st.error("Please fill all fields accurately.")
            else:
                ok, msg = db.create_access_request(r_name.strip(), r_email.strip(), r_phone.strip(), r_role)
                if ok:
                    st.success("Request sent to Admin! You will receive credentials via email once approved.")
                else:
                    st.error(msg)

else:
    user = st.session_state.user
    c1, c2 = st.columns([5, 1])
    with c1:
        st.markdown(f"### 👋 Welcome, {user['name']} (`{user['user_code']}` | Role: **{user['role'].upper()}**)")
    with c2:
        if st.button("🚪 Logout"):
            logout()
    st.divider()

    if user["role"] == "admin":
        t1, t2, t3, t4 = st.tabs([
            "👥 Manage Users & Batches", "➕ Create Direct User", "🏫 Courses & Batches", "📊 Capacity & Trainer Hours"
        ])

        batches = db.get_all_batches()
        batch_opts = [f"{b['course_name']} | {b['batch_name']}" for b in batches]

        with t1:
            users = db.get_all_users()
            st.dataframe(users, use_container_width=True)
            st.subheader("Update User Access, Password, Batch & Fee Status")
            user_map = {f"{u['user_code']} - {u['name']} ({u['email']})": u for u in users}
            sel_label = st.selectbox("Select User", list(user_map.keys()))
            sel_u = user_map[sel_label]

            colA, colB, colC, colD = st.columns(4)
            new_pwd = colA.text_input("Password", value=sel_u["password"])
            curr_b = f"{sel_u['course_name']} | {sel_u['batch_name']}"
            b_idx = batch_opts.index(curr_b) if curr_b in batch_opts else 0
            sel_b = colB.selectbox("Assign Course | Batch", batch_opts, index=b_idx)
            acc_state = colC.selectbox("Login Access", ["Allowed", "Blocked"], index=0 if sel_u["is_allowed"] == 1 else 1)
            fee_state = colD.selectbox("Fee Status", ["Paid", "Pending"], index=0 if sel_u["fee_status"] == "Paid" else 1)

            if st.button("Save & Notify User"):
                c_name, b_name = sel_b.split(" | ", 1)
                is_all = 1 if acc_state == "Allowed" else 0
                ok, msg = db.admin_update_user(sel_u["id"], new_pwd.strip(), is_all, fee_state, c_name, b_name)
                if ok:
                    mailer.send_credentials_email(sel_u["email"], sel_u["name"], sel_u["user_code"], sel_u["role"], new_pwd, acc_state)
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        with t2:
            d_name = st.text_input("Full Name", key="d_name")
            d_email = st.text_input("Email", key="d_email")
            d_phone = st.text_input("Mobile (10 digits)", max_chars=10, key="d_phone")
            d_pwd = st.text_input("Set Password", key="d_pwd")
            d_batch = st.selectbox("Course | Batch", batch_opts, key="d_batch")
            d_role = st.selectbox("Role", ["student", "trainer", "admin"], key="d_role")
            d_fee = st.selectbox("Fee Status", ["Paid", "Pending"], key="d_fee")
            if st.button("Create User"):
                c_name, b_name = d_batch.split(" | ", 1)
                ok, msg = db.admin_add_direct_user(d_name, d_email, d_phone, d_role, d_pwd, d_fee, c_name, b_name)
                if ok:
                    mailer.send_credentials_email(d_email, d_name, d_email, d_role, d_pwd, "Allowed")
                    st.success(msg)
                else:
                    st.error(msg)

        with t3:
            new_c = st.text_input("New Course Name (e.g., Python AI & ML)")
            new_b = st.text_input("New Batch Name (e.g., Morning Batch-A)")
            if st.button("Create Course Batch"):
                if new_c and new_b:
                    ok, msg = db.create_course_batch(new_c.strip(), new_b.strip())
                    st.success(msg) if ok else st.error(msg)
                    st.rerun()
            st.dataframe(batches, use_container_width=True)

        with t4:
            used, total = db.get_lms_capacity()
            st.metric("Active LMS Users", f"{used} / {total}")
            new_cap = st.number_input("Update Max Capacity", min_value=1, value=total)
            if st.button("Save Capacity"):
                db.set_lms_capacity(int(new_cap))
                st.success("Capacity updated!")
                st.rerun()
            st.subheader("Trainer Monthly Hours (Batch-Wise)")
            st.dataframe(db.get_trainer_monthly_hours(), use_container_width=True)

    elif user["role"] == "trainer":
        batches = db.get_all_batches()
        batch_opts = [f"{b['course_name']} | {b['batch_name']}" for b in batches]
        default_b = f"{user['course_name']} | {user['batch_name']}"
        sel_batch = st.selectbox("Select Active Course | Batch", batch_opts, index=batch_opts.index(default_b) if default_b in batch_opts else 0)
        act_course, act_batch = sel_batch.split(" | ", 1)

        t1, t2, t3, t4 = st.tabs(["🎥 Live Classes", "📚 Notes & Recordings", "📝 30-Q Assessment", "⏱️ My Monthly Hours"])

        with t1:
            topic = st.text_input("Class Topic")
            c1, c2, c3 = st.columns(3)
            plat = c1.selectbox("Platform", ["Google Meet", "Zoom"])
            c_date = c2.text_input("Date (YYYY-MM-DD)", value=datetime.now().strftime("%Y-%m-%d"))
            hrs = c3.number_input("Duration (Hours)", min_value=0.5, max_value=8.0, value=1.5, step=0.5)
            link = st.text_input("Meeting Link (Leave blank to auto-generate)")
            if st.button("Publish Live Class"):
                if not link:
                    code = "".join(random.choices(string.ascii_lowercase, k=10))
                    link = f"https://meet.google.com/{code[:3]}-{code[3:7]}-{code[7:]}" if plat == "Google Meet" else f"https://zoom.us/j/{random.randint(80000000000, 89999999999)}"
                if topic:
                    db.add_class_session(user["email"], user["name"], act_course, act_batch, topic, plat, link, c_date, hrs)
                    st.success(f"Published! Link: {link}")
            st.dataframe(db.get_classes_for_batch(act_course, act_batch), use_container_width=True)

        with t2:
            m_title = st.text_input("Material Title")
            m_type = st.selectbox("Type", ["Notes (PDF/HTML)", "Class Recording (Video/Link)"])
            up_file = st.file_uploader("Upload File (PDF, HTML, MP4, DOCX)", type=["pdf", "html", "htm", "docx", "mp4"])
            rec_url = st.text_input("OR Paste Recording URL")
            if st.button("Upload Material"):
                target = rec_url
                if up_file is not None:
                    save_path = os.path.join("academy_storage", f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{up_file.name}")
                    with open(save_path, "wb") as f:
                        f.write(up_file.getbuffer())
                    target = save_path
                if m_title and target:
                    db.add_material(user["name"], act_course, act_batch, m_title, m_type, target)
                    st.success("Material uploaded!")
            st.dataframe(db.get_materials_for_batch(act_course, act_batch), use_container_width=True)

        with t3:
            qs = db.get_questions_for_batch(act_course, act_batch)
            st.info(f"Questions uploaded for {act_course} ({act_batch}): **{len(qs)} / 30**")
            csv_up = st.file_uploader("Bulk Upload 30 Questions CSV", type=["csv"])
            if csv_up and st.button("Import CSV"):
                decoded = csv_up.read().decode("utf-8-sig")
                reader = csv.reader(io.StringIO(decoded))
                added = 0
                for row in reader:
                    if len(row) >= 6 and row[5].strip().upper() in ["A", "B", "C", "D"]:
                        ok, _ = db.add_question(act_course, act_batch, row[0], row[1], row[2], row[3], row[4], row[5])
                        if ok:
                            added += 1
                st.success(f"{added} questions added!")
                st.rerun()
            if st.button("Clear All Batch Questions"):
                db.clear_batch_questions(act_course, act_batch)
                st.rerun()
            st.dataframe(qs, use_container_width=True)

        with t4:
            st.dataframe(db.get_trainer_monthly_hours(user["email"]), use_container_width=True)

    elif user["role"] == "student":
        conn = db.get_conn()
        fresh = conn.execute("SELECT * FROM users WHERE email=?", (user["email"],)).fetchone()
        conn.close()
        user = dict(fresh)
        c_name, b_name = user["course_name"], user["batch_name"]

        st.info(f"📘 Enrolled Course: **{c_name}** | Batch: **{b_name}** | Fee Status: **{user['fee_status']}**")
        t1, t2, t3 = st.tabs(["🎥 Live Classes", "📚 Recordings & Notes", "🏆 Assessment & Certificate"])

        with t1:
            classes = db.get_classes_for_batch(c_name, b_name)
            for c in classes:
                st.write(f"**{c['class_date']}** — {c['topic']} ({c['platform']}) 👉 [Join Class]({c['meeting_link']})")

        with t2:
            mats = db.get_materials_for_batch(c_name, b_name)
            for m in mats:
                col1, col2 = st.columns([4, 1])
                col1.write(f"**{m['title']}** ({m['material_type']}) — Uploaded: {m['uploaded_at']}")
                if os.path.exists(m["file_or_link"]):
                    with open(m["file_or_link"], "rb") as f:
                        col2.download_button("Download", f, file_name=os.path.basename(m["file_or_link"]), key=f"mat_{m['id']}")
                else:
                    col2.markdown(f"[Open Link]({m['file_or_link']})")

        with t3:
            attempts = db.get_student_attempts(user["email"], c_name, b_name)
            st.write(f"Attempts Used: **{len(attempts)} / 3** (Minimum 50% required to pass)")
            if attempts:
                st.dataframe(attempts, use_container_width=True)

            qs = db.get_questions_for_batch(c_name, b_name)
            if len(attempts) < 3 and len(qs) > 0:
                with st.expander("📝 Start 30-Question Assessment"):
                    with st.form("exam_form"):
                        ans_dict = {}
                        for idx, q in enumerate(qs, start=1):
                            ans_dict[q["id"]] = (
                                st.radio(
                                    f"Q{idx}. {q['question_text']}",
                                    ["A", "B", "C", "D"],
                                    format_func=lambda x, q=q: f"{x}) {q['opt_' + x.lower()]}",
                                    key=f"q_{q['id']}"
                                ),
                                q["correct_opt"]
                            )
                        if st.form_submit_button("Submit Assessment"):
                            score = sum(1 for chosen, corr in ans_dict.values() if chosen == corr)
                            ok, pct = db.save_attempt(user["email"], c_name, b_name, score, len(qs))
                            if ok:
                                st.success(f"Submitted! Score: {score}/{len(qs)} ({pct}%)")
                                st.rerun()

            st.subheader("🎓 Certificate Download")
            if st.button("Check Eligibility & Generate Certificate"):
                eligible, msg, cert_data = db.check_certificate_eligibility(user["email"])
                if not eligible:
                    st.error(msg)
                else:
                    st.success(msg)
                    if HAS_PIL:
                        cert_path = generate_certificate_file(
                            cert_data["student_name"], user["user_code"],
                            cert_data["course_name"], cert_data["batch_name"],
                            cert_data["cert_code"], cert_data["percentage"], cert_data["issued_at"]
                        )
                        with open(cert_path, "rb") as f:
                            st.download_button("⬇️ Download Official Certificate (PNG)", f, file_name=f"{cert_data['cert_code']}.png")
                    else:
                        st.info(f"Official Certificate ID: **{cert_data['cert_code']}** | Issued to **{cert_data['student_name']}** ({cert_data['percentage']}%)")
