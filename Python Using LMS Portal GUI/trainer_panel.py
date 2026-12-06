import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import shutil
import random
import string
from datetime import datetime
import database as db
import mail_service as mailer
from assessment_engine import TrainerAssessmentWindow


class TrainerDashboard:
    def __init__(self, root, user, logout_callback):
        self.root = root
        self.user = user
        self.logout_callback = logout_callback
        self.active_course = user["course_name"]
        self.active_batch = user["batch_name"]

        os.makedirs("academy_storage", exist_ok=True)
        self.build_ui()
        self.refresh_data()

    def build_ui(self):
        header = tk.Frame(self.root, bg="#0d47a1", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header, text=f"TRAINER | {self.user['name']}",
            font=("Segoe UI", 12, "bold"), fg="white", bg="#0d47a1"
        ).pack(side="left", padx=15)

        # Batch Switcher for Trainer
        tk.Label(header, text="Active Batch:", font=("Segoe UI", 9, "bold"), fg="#bbdefb", bg="#0d47a1").pack(side="left", padx=(10, 4))
        batches = [f"{b['course_name']} | {b['batch_name']}" for b in db.get_all_batches()]
        self.batch_switch_var = tk.StringVar(value=f"{self.active_course} | {self.active_batch}")
        batch_cb = ttk.Combobox(header, textvariable=self.batch_switch_var, values=batches, state="readonly", width=28)
        batch_cb.pack(side="left", padx=4)
        batch_cb.bind("<<ComboboxSelected>>", self.on_batch_switch)

        tk.Button(
            header, text="Logout", bg="#c62828", fg="white", font=("Segoe UI", 9, "bold"),
            bd=0, padx=12, cursor="hand2", command=self.logout_callback
        ).pack(side="right", padx=15, pady=12)

        tk.Button(
            header, text="Upload 30-Q Assessment", bg="#4CAF50", fg="white", font=("Segoe UI", 9, "bold"),
            bd=0, padx=12, cursor="hand2", command=self.open_assessment_uploader
        ).pack(side="right", padx=6, pady=12)

        notebook = ttk.Notebook(self.root)
        notebook.pack(expand=True, fill="both", padx=15, pady=15)

        self.tab_classes = tk.Frame(notebook, bg="#ffffff")
        self.tab_materials = tk.Frame(notebook, bg="#ffffff")
        self.tab_hours = tk.Frame(notebook, bg="#ffffff")

        notebook.add(self.tab_classes, text="1. Batch Live Class (Zoom / G-Meet)")
        notebook.add(self.tab_materials, text="2. Batch Recordings & Notes (PDF/HTML)")
        notebook.add(self.tab_hours, text="3. My Monthly Teaching Hours")

        self.build_classes_tab()
        self.build_materials_tab()
        self.build_hours_tab()

    def on_batch_switch(self, event):
        val = self.batch_switch_var.get()
        if " | " in val:
            self.active_course, self.active_batch = val.split(" | ", 1)
            self.refresh_data()

    # ---------------- TAB 1: LIVE CLASS ----------------
    def build_classes_tab(self):
        form = tk.LabelFrame(self.tab_classes, text="Schedule Live Class for Selected Course & Batch", bg="#f9fbf9", font=("Segoe UI", 10, "bold"), padx=15, pady=10)
        form.pack(fill="x", padx=15, pady=10)

        tk.Label(form, text="Class Topic:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        self.topic_entry = tk.Entry(form, width=28, font=("Segoe UI", 10))
        self.topic_entry.grid(row=0, column=1, padx=8, pady=5)

        tk.Label(form, text="Platform:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", pady=5)
        self.platform_var = tk.StringVar(value="Google Meet")
        ttk.Combobox(form, textvariable=self.platform_var, values=["Google Meet", "Zoom"], state="readonly", width=15).grid(row=0, column=3, padx=8, pady=5)

        tk.Label(form, text="Duration (Hours):", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=0, column=4, sticky="w", pady=5)
        self.hours_entry = tk.Entry(form, width=10, font=("Segoe UI", 10))
        self.hours_entry.insert(0, "1.5")
        self.hours_entry.grid(row=0, column=5, padx=8, pady=5)

        tk.Label(form, text="Date (YYYY-MM-DD):", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        self.date_entry = tk.Entry(form, width=28, font=("Segoe UI", 10))
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.date_entry.grid(row=1, column=1, padx=8, pady=5)

        tk.Label(form, text="Meeting Link:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=1, column=2, sticky="w", pady=5)
        self.link_entry = tk.Entry(form, width=32, font=("Segoe UI", 10))
        self.link_entry.grid(row=1, column=3, columnspan=2, padx=8, pady=5)

        tk.Button(
            form, text="Auto-Generate", bg="#607d8b", fg="white", font=("Segoe UI", 8, "bold"),
            bd=0, padx=8, pady=4, command=self.generate_meeting_link
        ).grid(row=1, column=5, padx=5)

        tk.Button(
            form, text="Publish Class & Notify Batch Students", bg="#4CAF50", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=16, pady=6, cursor="hand2", command=self.publish_class
        ).grid(row=2, column=0, columnspan=6, pady=10)

        cols = ("ID", "Date", "Course | Batch", "Topic", "Platform", "Hours", "Meeting Link")
        self.class_tree = ttk.Treeview(self.tab_classes, columns=cols, show="headings", height=9)
        for c, w in zip(cols, [35, 90, 175, 180, 95, 60, 220]):
            self.class_tree.heading(c, text=c)
            self.class_tree.column(c, width=w, anchor="center")
        self.class_tree.pack(fill="both", expand=True, padx=15, pady=(0, 10))

    def generate_meeting_link(self):
        code = "".join(random.choices(string.ascii_lowercase, k=10))
        if self.platform_var.get() == "Google Meet":
            url = f"https://meet.google.com/{code[:3]}-{code[3:7]}-{code[7:]}"
        else:
            url = f"https://zoom.us/j/{random.randint(80000000000, 89999999999)}"
        self.link_entry.delete(0, tk.END)
        self.link_entry.insert(0, url)

    def publish_class(self):
        topic = self.topic_entry.get().strip()
        platform = self.platform_var.get()
        link = self.link_entry.get().strip()
        c_date = self.date_entry.get().strip()
        try:
            hrs_val = float(self.hours_entry.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Duration must be a number.")
            return

        if not topic or not link or len(c_date) != 10:
            messagebox.showerror("Error", "Please enter Topic, Date, and Link.")
            return

        db.add_class_session(
            self.user["email"], self.user["name"], self.active_course, self.active_batch,
            topic, platform, link, c_date, hrs_val
        )

        # Notify ONLY students enrolled in this Course & Batch
        batch_students = [
            u["email"] for u in db.get_all_users()
            if u["role"] == "student" and u["is_allowed"] == 1
            and u["course_name"] == self.active_course and u["batch_name"] == self.active_batch
        ]
        if batch_students:
            mailer.send_class_notification(
                batch_students, f"[{self.active_course} - {self.active_batch}] {topic}", platform, link, c_date
            )

        messagebox.showinfo("Class Published", f"Class published for {self.active_course} ({self.active_batch})!")
        self.topic_entry.delete(0, tk.END)
        self.link_entry.delete(0, tk.END)
        self.refresh_data()

    # ---------------- TAB 2: RECORDINGS & NOTES ----------------
    def build_materials_tab(self):
        box = tk.LabelFrame(self.tab_materials, text="Upload Recording or Notes (PDF / HTML) for Selected Batch", bg="#f9fbf9", font=("Segoe UI", 10, "bold"), padx=15, pady=10)
        box.pack(fill="x", padx=15, pady=10)

        tk.Label(box, text="Title / Lecture Name:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        self.mat_title = tk.Entry(box, width=30, font=("Segoe UI", 10))
        self.mat_title.grid(row=0, column=1, padx=8, pady=5)

        tk.Label(box, text="Material Type:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", pady=5)
        self.mat_type_var = tk.StringVar(value="Notes (PDF/HTML)")
        ttk.Combobox(box, textvariable=self.mat_type_var, values=["Notes (PDF/HTML)", "Class Recording (Video/Link)"], state="readonly", width=24).grid(row=0, column=3, padx=8, pady=5)

        tk.Label(box, text="File Path or Recording URL:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        self.mat_path = tk.Entry(box, width=45, font=("Segoe UI", 10))
        self.mat_path.grid(row=1, column=1, columnspan=2, padx=8, pady=5)

        tk.Button(
            box, text="Browse File (PDF/HTML/MP4)", bg="#2c3e50", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, padx=10, pady=4, command=self.browse_file
        ).grid(row=1, column=3, padx=8)

        tk.Button(
            box, text="Upload to Batch Portal", bg="#4CAF50", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=18, pady=6, cursor="hand2", command=self.save_material
        ).grid(row=2, column=0, columnspan=4, pady=10)

        cols = ("ID", "Course | Batch", "Title", "Type", "File / Link", "Uploaded At")
        self.mat_tree = ttk.Treeview(self.tab_materials, columns=cols, show="headings", height=9)
        for c, w in zip(cols, [35, 175, 185, 145, 210, 115]):
            self.mat_tree.heading(c, text=c)
            self.mat_tree.column(c, width=w, anchor="center")
        self.mat_tree.pack(fill="both", expand=True, padx=15, pady=(0, 10))

    def browse_file(self):
        filepath = filedialog.askopenfilename(
            title="Select Notes or Recording",
            filetypes=[("Supported Files", "*.pdf *.html *.htm *.docx *.txt *.mp4 *.mkv"), ("All Files", "*.*")]
        )
        if filepath:
            self.mat_path.delete(0, tk.END)
            self.mat_path.insert(0, filepath)

    def save_material(self):
        title = self.mat_title.get().strip()
        m_type = self.mat_type_var.get()
        src = self.mat_path.get().strip()
        if not title or not src:
            messagebox.showerror("Error", "Provide both Title and File/Link.")
            return

        final_location = src
        if os.path.isfile(src):
            filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{os.path.basename(src)}"
            dest = os.path.join("academy_storage", filename)
            shutil.copy2(src, dest)
            final_location = dest

        db.add_material(self.user["name"], self.active_course, self.active_batch, title, m_type, final_location)
        messagebox.showinfo("Uploaded", f"Uploaded for {self.active_course} ({self.active_batch})!")
        self.mat_title.delete(0, tk.END)
        self.mat_path.delete(0, tk.END)
        self.refresh_data()

    # ---------------- TAB 3: MONTHLY HOURS ----------------
    def build_hours_tab(self):
        frame = tk.Frame(self.tab_hours, bg="#ffffff", padx=15, pady=15)
        frame.pack(fill="both", expand=True)

        cols = ("Trainer", "Course", "Batch", "Month (YYYY-MM)", "Classes", "Total Hours")
        self.my_hours_tree = ttk.Treeview(frame, columns=cols, show="headings", height=14)
        for c, w in zip(cols, [140, 160, 120, 120, 90, 110]):
            self.my_hours_tree.heading(c, text=c)
            self.my_hours_tree.column(c, width=w, anchor="center")
        self.my_hours_tree.pack(fill="both", expand=True)

    def open_assessment_uploader(self):
        TrainerAssessmentWindow(self.root, self.active_course, self.active_batch)

    def refresh_data(self):
        for i in self.class_tree.get_children():
            self.class_tree.delete(i)
        for c in db.get_classes_for_batch(self.active_course, self.active_batch):
            self.class_tree.insert("", "end", values=(
                c["id"], c["class_date"], f"{c['course_name']} | {c['batch_name']}",
                c["topic"], c["platform"], f"{c['duration_hours']}h", c["meeting_link"]
            ))

        for i in self.mat_tree.get_children():
            self.mat_tree.delete(i)
        for m in db.get_materials_for_batch(self.active_course, self.active_batch):
            self.mat_tree.insert("", "end", values=(
                m["id"], f"{m['course_name']} | {m['batch_name']}",
                m["title"], m["material_type"], m["file_or_link"], m["uploaded_at"]
            ))

        for i in self.my_hours_tree.get_children():
            self.my_hours_tree.delete(i)
        for h in db.get_trainer_monthly_hours(self.user["email"]):
            self.my_hours_tree.insert("", "end", values=(
                h["trainer_name"], h["course_name"], h["batch_name"],
                h["month_year"], h["total_classes"], f"{h['total_hours']} hrs"
            ))