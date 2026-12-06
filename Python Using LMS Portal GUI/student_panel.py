import tkinter as tk
from tkinter import ttk, messagebox
import os
import webbrowser
import database as db
import mail_service as mailer
from assessment_engine import StudentExamWindow
from certificate_gen import generate_certificate_file


class StudentDashboard:
    def __init__(self, root, user, logout_callback):
        self.root = root
        self.user = user
        self.logout_callback = logout_callback

        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        header = tk.Frame(self.root, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text=f"STUDENT | {self.user['name']}  [{self.user['course_name']} - {self.user['batch_name']}]",
            font=("Segoe UI", 12, "bold"), fg="white", bg="#2c3e50"
        ).pack(side="left", padx=18)

        tk.Button(
            header, text="Logout", bg="#c62828", fg="white", font=("Segoe UI", 9, "bold"),
            bd=0, padx=14, cursor="hand2", command=self.logout_callback
        ).pack(side="right", padx=18, pady=12)

        self.fee_badge = tk.Label(
            header, text="Fee Status: Checking...", font=("Segoe UI", 9, "bold"),
            bg="#fff3e0", fg="#e65100", padx=10, pady=4
        )
        self.fee_badge.pack(side="right", padx=8)

        notebook = ttk.Notebook(self.root)
        notebook.pack(expand=True, fill="both", padx=15, pady=15)

        self.tab_live = tk.Frame(notebook, bg="#ffffff")
        self.tab_materials = tk.Frame(notebook, bg="#ffffff")
        self.tab_exam_cert = tk.Frame(notebook, bg="#ffffff")

        notebook.add(self.tab_live, text="1. My Batch Live Classes")
        notebook.add(self.tab_materials, text="2. My Batch Recordings & Notes")
        notebook.add(self.tab_exam_cert, text="3. Batch Assessment & Certificate")

        self.build_live_tab()
        self.build_materials_tab()
        self.build_exam_cert_tab()

    # ---------------- TAB 1: LIVE CLASSES ----------------
    def build_live_tab(self):
        frame = tk.Frame(self.tab_live, bg="#ffffff", padx=15, pady=15)
        frame.pack(fill="both", expand=True)

        cols = ("ID", "Date", "Trainer", "Topic", "Platform", "Meeting Link")
        self.live_tree = ttk.Treeview(frame, columns=cols, show="headings", height=13)
        for c, w in zip(cols, [40, 95, 140, 210, 100, 260]):
            self.live_tree.heading(c, text=c)
            self.live_tree.column(c, width=w, anchor="center")
        self.live_tree.pack(fill="both", expand=True)

        tk.Button(
            frame, text="Join Selected Live Class", bg="#4CAF50", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=18, pady=8, cursor="hand2", command=self.join_selected_class
        ).pack(pady=10)

    def join_selected_class(self):
        sel = self.live_tree.selection()
        if not sel:
            messagebox.showwarning("Select Class", "Please select a class row first.")
            return
        webbrowser.open(self.live_tree.item(sel[0])["values"][5])

    # ---------------- TAB 2: RECORDINGS & NOTES ----------------
    def build_materials_tab(self):
        frame = tk.Frame(self.tab_materials, bg="#ffffff", padx=15, pady=15)
        frame.pack(fill="both", expand=True)

        cols = ("ID", "Title", "Type", "Uploaded By", "File / URL", "Date")
        self.mat_tree = ttk.Treeview(frame, columns=cols, show="headings", height=13)
        for c, w in zip(cols, [40, 210, 150, 130, 210, 110]):
            self.mat_tree.heading(c, text=c)
            self.mat_tree.column(c, width=w, anchor="center")
        self.mat_tree.pack(fill="both", expand=True)

        tk.Button(
            frame, text="Open Selected Recording / PDF / HTML Notes", bg="#0d47a1", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=18, pady=8, cursor="hand2", command=self.open_selected_material
        ).pack(pady=10)

    def open_selected_material(self):
        sel = self.mat_tree.selection()
        if not sel:
            messagebox.showwarning("Select Item", "Please select a recording or note first.")
            return
        target = self.mat_tree.item(sel[0])["values"][4]
        if os.path.exists(target):
            webbrowser.open(os.path.abspath(target))
        else:
            webbrowser.open(target)

    # ---------------- TAB 3: ASSESSMENT & CERTIFICATE ----------------
    def build_exam_cert_tab(self):
        container = tk.Frame(self.tab_exam_cert, bg="#ffffff", padx=20, pady=15)
        container.pack(fill="both", expand=True)

        top_box = tk.Frame(container, bg="#f1f8e9", bd=1, relief="groove", padx=15, pady=12)
        top_box.pack(fill="x", pady=(0, 12))

        self.attempt_summary_lbl = tk.Label(
            top_box, text="Attempts Used: 0 / 3 | Best Score: 0%",
            font=("Segoe UI", 11, "bold"), bg="#f1f8e9", fg="#1b5e20"
        )
        self.attempt_summary_lbl.pack(side="left")

        tk.Button(
            top_box, text="Start Batch 30-Q Assessment", bg="#4CAF50", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=16, pady=7, cursor="hand2", command=self.launch_exam
        ).pack(side="right")

        cols = ("Attempt No.", "Score", "Total Questions", "Percentage", "Result", "Submitted At")
        self.att_tree = ttk.Treeview(container, columns=cols, show="headings", height=6)
        for c, w in zip(cols, [100, 90, 120, 110, 110, 180]):
            self.att_tree.heading(c, text=c)
            self.att_tree.column(c, width=w, anchor="center")
        self.att_tree.pack(fill="x", pady=8)

        cert_box = tk.LabelFrame(
            container, text="Certificate Request & Download (Requires >= 50% Score & Fee = Paid)",
            bg="#ffffff", font=("Segoe UI", 10, "bold"), padx=15, pady=12
        )
        cert_box.pack(fill="x", pady=12)

        self.cert_status_lbl = tk.Label(
            cert_box, text="Checking eligibility...", font=("Segoe UI", 10), bg="#ffffff", fg="#444"
        )
        self.cert_status_lbl.pack(side="left")

        tk.Button(
            cert_box, text="Request & Download Certificate", bg="#ff8f00", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=16, pady=7, cursor="hand2", command=self.request_certificate
        ).pack(side="right")

    def launch_exam(self):
        c_name, b_name = self.user["course_name"], self.user["batch_name"]
        attempts = db.get_student_attempts(self.user["email"], c_name, b_name)
        if len(attempts) >= 3:
            messagebox.showerror("Attempt Limit Reached", "You have already used all 3 allowed attempts.")
            return
        questions = db.get_questions_for_batch(c_name, b_name)
        if len(questions) == 0:
            messagebox.showwarning("No Questions", f"No assessment uploaded yet for {c_name} ({b_name}).")
            return
        StudentExamWindow(self.root, self.user, self.refresh_all)

    def request_certificate(self):
        eligible, msg, cert_data = db.check_certificate_eligibility(self.user["email"])
        if not eligible:
            messagebox.showerror("Certificate Locked", msg)
            return

        out_path = generate_certificate_file(
            cert_data["student_name"],
            self.user["user_code"],
            cert_data["course_name"],
            cert_data["batch_name"],
            cert_data["cert_code"],
            cert_data["percentage"],
            cert_data["issued_at"]
        )
        mailer.send_certificate_email(
            self.user["email"], cert_data["student_name"], cert_data["cert_code"], cert_data["percentage"]
        )
        messagebox.showinfo("Certificate Issued!", f"{msg}\n\nSaved at: {out_path}\nOpening certificate...")
        webbrowser.open(os.path.abspath(out_path))
        self.refresh_all()

    def refresh_all(self):
        conn = db.get_conn()
        fresh_user = conn.execute("SELECT * FROM users WHERE email=?", (self.user["email"],)).fetchone()
        conn.close()
        if fresh_user:
            self.user = dict(fresh_user)

        c_name, b_name = self.user["course_name"], self.user["batch_name"]
        fee = self.user["fee_status"]

        if fee == "Paid":
            self.fee_badge.config(text="Fee Status: PAID", bg="#e8f5e9", fg="#2e7d32")
        else:
            self.fee_badge.config(text="Fee Status: PENDING (Certificate Locked)", bg="#ffebee", fg="#c62828")

        for i in self.live_tree.get_children():
            self.live_tree.delete(i)
        for c in db.get_classes_for_batch(c_name, b_name):
            self.live_tree.insert("", "end", values=(
                c["id"], c["class_date"], c["trainer_name"], c["topic"], c["platform"], c["meeting_link"]
            ))

        for i in self.mat_tree.get_children():
            self.mat_tree.delete(i)
        for m in db.get_materials_for_batch(c_name, b_name):
            self.mat_tree.insert("", "end", values=(
                m["id"], m["title"], m["material_type"], m["trainer_name"], m["file_or_link"], m["uploaded_at"]
            ))

        for i in self.att_tree.get_children():
            self.att_tree.delete(i)
        attempts = db.get_student_attempts(self.user["email"], c_name, b_name)
        best_pct = 0.0
        for a in attempts:
            res = "PASS (>=50%)" if a["percentage"] >= 50 else "FAIL (<50%)"
            if a["percentage"] > best_pct:
                best_pct = a["percentage"]
            self.att_tree.insert("", "end", values=(
                f"Attempt {a['attempt_no']}/3", a["score"], a["total_q"], f"{a['percentage']}%", res, a["submitted_at"]
            ))

        self.attempt_summary_lbl.config(text=f"Attempts Used: {len(attempts)} / 3  |  Best Score: {best_pct}%")
        if fee != "Paid":
            self.cert_status_lbl.config(text="Status: Locked (Fee is Pending with Admin)", fg="#c62828")
        elif best_pct < 50.0:
            self.cert_status_lbl.config(text="Status: Locked (Minimum 50% score required)", fg="#e65100")
        else:
            self.cert_status_lbl.config(text="Status: UNLOCKED & ELIGIBLE! Click button to download.", fg="#2e7d32")