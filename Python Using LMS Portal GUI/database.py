import sqlite3
from datetime import datetime

DB_NAME = "lagviora_lms.db"


def get_conn():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(cur, table, col_name, col_def):
    existing_cols = [row[1] for row in cur.execute(f"PRAGMA table_info({table})").fetchall()]
    if col_name not in existing_cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    # 1. Settings Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('total_capacity', '100')")

    # 2. Courses & Batches Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT NOT NULL,
            batch_name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(course_name, batch_name)
        )
    """)
    cur.execute("""
        INSERT OR IGNORE INTO batches (course_name, batch_name, created_at)
        VALUES ('General Foundation', 'Batch-01', ?)
    """, (datetime.now().strftime("%Y-%m-%d"),))

    # 3. Users Table (with course_name & batch_name)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_code TEXT UNIQUE,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            course_name TEXT DEFAULT 'General Foundation',
            batch_name TEXT DEFAULT 'Batch-01',
            is_allowed INTEGER DEFAULT 0,
            fee_status TEXT DEFAULT 'Pending',
            created_at TEXT
        )
    """)

    # 4. Live Classes & Trainer Hours Table (Batch-specific)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trainer_email TEXT NOT NULL,
            trainer_name TEXT NOT NULL,
            course_name TEXT NOT NULL DEFAULT 'General Foundation',
            batch_name TEXT NOT NULL DEFAULT 'Batch-01',
            topic TEXT NOT NULL,
            platform TEXT NOT NULL,
            meeting_link TEXT NOT NULL,
            class_date TEXT NOT NULL,
            month_year TEXT NOT NULL,
            duration_hours REAL NOT NULL
        )
    """)

    # 5. Recordings & Notes Table (Batch-specific)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trainer_name TEXT NOT NULL,
            course_name TEXT NOT NULL DEFAULT 'General Foundation',
            batch_name TEXT NOT NULL DEFAULT 'Batch-01',
            title TEXT NOT NULL,
            material_type TEXT NOT NULL,
            file_or_link TEXT NOT NULL,
            uploaded_at TEXT NOT NULL
        )
    """)

    # 6. Assessment Questions Table (Batch-specific 30 MCQs)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT NOT NULL DEFAULT 'General Foundation',
            batch_name TEXT NOT NULL DEFAULT 'Batch-01',
            question_text TEXT NOT NULL,
            opt_a TEXT NOT NULL,
            opt_b TEXT NOT NULL,
            opt_c TEXT NOT NULL,
            opt_d TEXT NOT NULL,
            correct_opt TEXT NOT NULL
        )
    """)

    # 7. Student Assessment Attempts Table (Max 3 Attempts per Course/Batch)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_email TEXT NOT NULL,
            course_name TEXT NOT NULL DEFAULT 'General Foundation',
            batch_name TEXT NOT NULL DEFAULT 'Batch-01',
            attempt_no INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_q INTEGER NOT NULL,
            percentage REAL NOT NULL,
            submitted_at TEXT NOT NULL
        )
    """)

    # 8. Certificate Requests Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_email TEXT UNIQUE NOT NULL,
            student_name TEXT NOT NULL,
            course_name TEXT NOT NULL DEFAULT 'General Foundation',
            batch_name TEXT NOT NULL DEFAULT 'Batch-01',
            cert_code TEXT UNIQUE NOT NULL,
            percentage REAL NOT NULL,
            status TEXT DEFAULT 'Issued',
            issued_at TEXT NOT NULL
        )
    """)

    # Auto-Migrate old database tables if they already existed without course/batch columns
    for tbl in ["users", "classes", "materials", "questions", "attempts", "certificates"]:
        _ensure_column(cur, tbl, "course_name", "TEXT DEFAULT 'General Foundation'")
        _ensure_column(cur, tbl, "batch_name", "TEXT DEFAULT 'Batch-01'")

    # Default Admin Account
    cur.execute("""
        INSERT OR IGNORE INTO users (user_code, name, email, phone, password, role, course_name, batch_name, is_allowed, fee_status, created_at)
        VALUES ('ADM-001', 'Lagviora Admin', 'admin@lagviora.com', '9999999999', 'admin123', 'admin', 'All Courses', 'All Batches', 1, 'Paid', ?)
    """, (datetime.now().strftime("%Y-%m-%d %H:%M"),))

    conn.commit()
    conn.close()


# ---------------- BATCHES ----------------
def create_course_batch(course_name, batch_name):
    conn = get_conn()
    try:
        conn.execute("""
            INSERT INTO batches (course_name, batch_name, created_at)
            VALUES (?, ?, ?)
        """, (course_name, batch_name, datetime.now().strftime("%Y-%m-%d")))
        conn.commit()
        return True, f"Batch '{course_name} - {batch_name}' created successfully."
    except sqlite3.IntegrityError:
        return False, "This Course & Batch combination already exists."
    finally:
        conn.close()


def get_all_batches():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM batches ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------------- CAPACITY & AUTH ----------------
def get_lms_capacity():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key='total_capacity'")
    total = int(cur.fetchone()["value"])
    cur.execute("SELECT COUNT(*) as cnt FROM users WHERE is_allowed=1 AND role != 'admin'")
    used = cur.fetchone()["cnt"]
    conn.close()
    return used, total


def set_lms_capacity(new_cap):
    conn = get_conn()
    conn.execute("UPDATE settings SET value=? WHERE key='total_capacity'", (str(new_cap),))
    conn.commit()
    conn.close()


def authenticate_user(role, uid, password, phone):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM users 
        WHERE role=? AND (email=? OR user_code=?) AND password=? AND phone=?
    """, (role, uid, uid, password, phone))
    row = cur.fetchone()
    conn.close()

    if not row:
        return False, "Invalid User ID, Password, Role, or Mobile Number."
    if row["is_allowed"] == 0:
        return False, "Your login access is currently PENDING or BLOCKED by Admin."
    return True, dict(row)


def create_access_request(name, email, phone, role):
    used, total = get_lms_capacity()
    if used >= total:
        return False, f"LMS Capacity Full ({used}/{total}). Contact Admin to increase limit."

    conn = get_conn()
    try:
        prefix = "TRN" if role == "trainer" else "STU"
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) as cnt FROM users")
        next_num = cur.fetchone()["cnt"] + 101
        user_code = f"{prefix}-{next_num}"

        cur.execute("""
            INSERT INTO users (user_code, name, email, phone, password, role, course_name, batch_name, is_allowed, fee_status, created_at)
            VALUES (?, ?, ?, ?, 'PENDING_SET', ?, 'General Foundation', 'Batch-01', 0, 'Pending', ?)
        """, (user_code, name, email, phone, role, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        return True, "Request registered."
    except sqlite3.IntegrityError:
        return False, "This Email ID is already registered."
    finally:
        conn.close()


# ---------------- ADMIN CONTROLS ----------------
def get_all_users():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM users ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def admin_update_user(user_id, password, is_allowed, fee_status, course_name, batch_name):
    if is_allowed == 1:
        used, total = get_lms_capacity()
        conn = get_conn()
        curr_allowed = conn.execute("SELECT is_allowed, role FROM users WHERE id=?", (user_id,)).fetchone()
        conn.close()
        if curr_allowed["is_allowed"] == 0 and curr_allowed["role"] != "admin" and used >= total:
            return False, f"Cannot allow user: LMS Capacity ({total}) reached!"

    conn = get_conn()
    conn.execute("""
        UPDATE users SET password=?, is_allowed=?, fee_status=?, course_name=?, batch_name=? WHERE id=?
    """, (password, is_allowed, fee_status, course_name, batch_name, user_id))
    conn.commit()
    conn.close()
    return True, "User & Batch assignment updated successfully."


def admin_add_direct_user(name, email, phone, role, password, fee_status, course_name, batch_name):
    used, total = get_lms_capacity()
    if role != "admin" and used >= total:
        return False, f"LMS Capacity ({total}) is full!"
    conn = get_conn()
    try:
        prefix = "ADM" if role == "admin" else ("TRN" if role == "trainer" else "STU")
        cnt = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"] + 101
        ucode = f"{prefix}-{cnt}"
        conn.execute("""
            INSERT INTO users (user_code, name, email, phone, password, role, course_name, batch_name, is_allowed, fee_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
        """, (ucode, name, email, phone, password, role, course_name, batch_name, fee_status, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        return True, f"User {ucode} created in {course_name} ({batch_name})."
    except sqlite3.IntegrityError:
        return False, "Email already exists."
    finally:
        conn.close()


# ---------------- CLASSES, HOURS & MATERIALS ----------------
def add_class_session(trainer_email, trainer_name, course_name, batch_name, topic, platform, link, class_date, duration_hours):
    month_year = class_date[:7]
    conn = get_conn()
    conn.execute("""
        INSERT INTO classes (trainer_email, trainer_name, course_name, batch_name, topic, platform, meeting_link, class_date, month_year, duration_hours)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (trainer_email, trainer_name, course_name, batch_name, topic, platform, link, class_date, month_year, float(duration_hours)))
    conn.commit()
    conn.close()


def get_classes_for_batch(course_name, batch_name):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM classes WHERE course_name=? AND batch_name=? ORDER BY id DESC
    """, (course_name, batch_name)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_trainer_monthly_hours(trainer_email=None):
    conn = get_conn()
    if trainer_email:
        rows = conn.execute("""
            SELECT trainer_name, course_name, batch_name, month_year, COUNT(*) as total_classes, SUM(duration_hours) as total_hours
            FROM classes WHERE trainer_email=?
            GROUP BY course_name, batch_name, month_year ORDER BY month_year DESC
        """, (trainer_email,)).fetchall()
    else:
        rows = conn.execute("""
            SELECT trainer_name, course_name, batch_name, month_year, COUNT(*) as total_classes, SUM(duration_hours) as total_hours
            FROM classes GROUP BY trainer_email, course_name, batch_name, month_year ORDER BY month_year DESC
        """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_material(trainer_name, course_name, batch_name, title, m_type, path_or_link):
    conn = get_conn()
    conn.execute("""
        INSERT INTO materials (trainer_name, course_name, batch_name, title, material_type, file_or_link, uploaded_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (trainer_name, course_name, batch_name, title, m_type, path_or_link, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()


def get_materials_for_batch(course_name, batch_name):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM materials WHERE course_name=? AND batch_name=? ORDER BY id DESC
    """, (course_name, batch_name)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------------- ASSESSMENT & CERTIFICATE ----------------
def add_question(course_name, batch_name, q_text, a, b, c, d, correct):
    conn = get_conn()
    cnt = conn.execute("""
        SELECT COUNT(*) as c FROM questions WHERE course_name=? AND batch_name=?
    """, (course_name, batch_name)).fetchone()["c"]
    if cnt >= 30:
        conn.close()
        return False, f"Maximum 30 questions limit reached for {course_name} ({batch_name})!"
    conn.execute("""
        INSERT INTO questions (course_name, batch_name, question_text, opt_a, opt_b, opt_c, opt_d, correct_opt)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (course_name, batch_name, q_text, a, b, c, d, correct.upper()))
    conn.commit()
    conn.close()
    return True, f"Question {cnt + 1}/30 saved for {batch_name}."


def clear_batch_questions(course_name, batch_name):
    conn = get_conn()
    conn.execute("DELETE FROM questions WHERE course_name=? AND batch_name=?", (course_name, batch_name))
    conn.commit()
    conn.close()


def get_questions_for_batch(course_name, batch_name):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM questions WHERE course_name=? AND batch_name=? ORDER BY id ASC
    """, (course_name, batch_name)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_student_attempts(student_email, course_name, batch_name):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM attempts WHERE student_email=? AND course_name=? AND batch_name=? ORDER BY attempt_no ASC
    """, (student_email, course_name, batch_name)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_attempt(student_email, course_name, batch_name, score, total_q):
    attempts = get_student_attempts(student_email, course_name, batch_name)
    if len(attempts) >= 3:
        return False, "Maximum 3 attempts already used."
    attempt_no = len(attempts) + 1
    pct = round((score / total_q) * 100, 2) if total_q > 0 else 0.0
    conn = get_conn()
    conn.execute("""
        INSERT INTO attempts (student_email, course_name, batch_name, attempt_no, score, total_q, percentage, submitted_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (student_email, course_name, batch_name, attempt_no, score, total_q, pct, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()
    return True, pct


def check_certificate_eligibility(student_email):
    conn = get_conn()
    user = conn.execute("SELECT * FROM users WHERE email=?", (student_email,)).fetchone()
    if not user:
        conn.close()
        return False, "User not found.", None

    course_name = user["course_name"]
    batch_name = user["batch_name"]
    best = conn.execute("""
        SELECT MAX(percentage) as max_pct FROM attempts 
        WHERE student_email=? AND course_name=? AND batch_name=?
    """, (student_email, course_name, batch_name)).fetchone()
    cert = conn.execute("SELECT * FROM certificates WHERE student_email=?", (student_email,)).fetchone()
    conn.close()

    fee_status = user["fee_status"]
    max_pct = best["max_pct"] if best["max_pct"] is not None else 0.0

    if fee_status != "Paid":
        return False, "FEE PENDING: Your fee is pending. Clear your fee with Admin to unlock Certificate.", None
    if max_pct < 50.0:
        return False, f"SCORE LOW ({max_pct}%): Minimum 50% required in {course_name} ({batch_name}) Assessment.", None

    if not cert:
        cert_code = f"LAGV-{user['user_code']}-{datetime.now().strftime('%Y%m')}"
        conn = get_conn()
        conn.execute("""
            INSERT INTO certificates (student_email, student_name, course_name, batch_name, cert_code, percentage, issued_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (student_email, user["name"], course_name, batch_name, cert_code, max_pct, datetime.now().strftime("%Y-%m-%d")))
        conn.commit()
        cert = conn.execute("SELECT * FROM certificates WHERE student_email=?", (student_email,)).fetchone()
        conn.close()

    return True, "Eligible! Certificate Ready.", dict(cert)