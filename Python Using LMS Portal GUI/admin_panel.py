import tkinter as tk
from tkinter import ttk, messagebox
import random
import string
import database as db
import mail_service as mailer
from batch_manager import CourseBatchManagerWindow


class AdminDashboard:
    def __init__(self, root, user, logout_callback):
        self.root = root
        self.user = user
        self.logout_callback = logout_callback
        self.selected_user_id = None

        self.build_ui()
        self.refresh_all()

    def get_batch_options(self):
        batches = db.get_all_batches()
        return [f"{b['course_name']} | {b['batch_name']}" for b in batches]

    def build_ui(self):
        header = tk.Frame(self.root, bg="#1b5e20", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header, text=f"ADMIN PANEL | {self.user['name']}",
            font=("Segoe UI", 13, "bold"), fg="white", bg="#1b5e20"
        ).pack(side="left", padx=20)

        tk.Button(
            header, text="Logout", bg="#c62828", fg="white", font=("Segoe UI", 10, "bold"),
            bd=0, padx=15, cursor="hand2", command=self.logout_callback
        ).pack(side="right", padx=15, pady=12)

        tk.Button(
            header, text="+ Manage Courses & Batches", bg="#ff8f00", fg="white", font=("Segoe UI", 10, "bold"),
            bd=0, padx=14, cursor="hand2", command=self.open_batch_manager
        ).pack(side="right", padx=8, pady=12)

        self.cap_badge = tk.Label(
            header, text="Capacity: 0/0", font=("Segoe UI", 10, "bold"),
            bg="#e8f5e9", fg="#1b5e20", padx=10, pady=4
        )
        self.cap_badge.pack(side="right", padx=8)

        notebook = ttk.Notebook(self.root)
        notebook.pack(expand=True, fill="both", padx=15, pady=15)

        self.tab_users = tk.Frame(notebook, bg="#ffffff")
        self.tab_add_user = tk.Frame(notebook, bg="#ffffff")
        self.tab_capacity = tk.Frame(notebook, bg="#ffffff")
        self.tab_hours = tk.Frame(notebook, bg="#ffffff")

        notebook.add(self.tab_users, text="1. Manage Users, Batches & Fees")
        notebook.add(self.tab_add_user, text="2. Create Direct User")
        notebook.add(self.tab_capacity, text="3. LMS Capacity")
        notebook.add(self.tab_hours, text="4. Trainer Monthly Hours (Batch-Wise)")

        self.build_users_tab()
        self.build_add_user_tab()
        self.build_capacity_tab()
        self.build_hours_tab()

    def open_batch_manager(self):
        CourseBatchManagerWindow(self.root, self.refresh_all)

    # ---------------- TAB 1: MANAGE USERS ----------------
    def build_users_tab(self):
        top_frame = tk.Frame(self.tab_users, bg="#ffffff")
        top_frame.pack(fill="both", expand=True, padx=10, pady=10)

        cols = ("ID", "Code", "Name", "Email", "Role", "Course", "Batch", "Password", "Access", "Fee")
        self.user_tree = ttk.Treeview(top_frame, columns=cols, show="headings", height=11)
        widths = [35, 70, 115, 145, 65, 125, 95, 85, 65, 65]
        for c, w in zip(cols, widths):
            self.user_tree.heading(c, text=c)
            self.user_tree.column(c, width=w, anchor="center")
        self.user_tree.pack(fill="both", expand=True)
        self.user_tree.bind("<<TreeviewSelect>>", self.on_user_select)

        edit_frame = tk.LabelFrame(
            self.tab_users, text="Admin Action: Assign Course/Batch, Password, Access & Fee",
            bg="#f9fbf9", font=("Segoe UI", 10, "bold"), padx=12, pady=10
        )
        edit_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.sel_info_lbl = tk.Label(edit_frame, text="Select any user row above to configure.", bg="#f9fbf9", fg="#555", font=("Segoe UI", 9, "italic"))
        self.sel_info_lbl.grid(row=0, column=0, columnspan=8, sticky="w", pady=(0, 6))

        tk.Label(edit_frame, text="Course | Batch:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, padx=4, pady=4)
        self.edit_batch_var = tk.StringVar()
        self.edit_batch_cb = ttk.Combobox(edit_frame, textvariable=self.edit_batch_var, values=self.get_batch_options(), state="readonly", width=28)
        self.edit_batch_cb.grid(row=1, column=1, columnspan=2, padx=4, pady=4)

        tk.Label(edit_frame, text="Password:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=1, column=3, padx=4, pady=4)
        self.edit_pass_entry = tk.Entry(edit_frame, width=14, font=("Segoe UI", 9))
        self.edit_pass_entry.grid(row=1, column=4, padx=4, pady=4)

        tk.Button(edit_frame, text="Gen", bg="#607d8b", fg="white", font=("Segoe UI", 8, "bold"), bd=0, padx=6, pady=3, command=self.generate_random_pass).grid(row=1, column=5, padx=3)

        tk.Label(edit_frame, text="Access:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=2, column=0, padx=4, pady=4)
        self.edit_access_var = tk.StringVar(value="Allowed")
        ttk.Combobox(edit_frame, textvariable=self.edit_access_var, values=["Allowed", "Blocked"], state="readonly", width=12).grid(row=2, column=1, padx=4, pady=4, sticky="w")

        tk.Label(edit_frame, text="Fee Status:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=2, column=2, padx=4, pady=4)
        self.edit_fee_var = tk.StringVar(value="Pending")
        ttk.Combobox(edit_frame, textvariable=self.edit_fee_var, values=["Paid", "Pending"], state="readonly", width=12).grid(row=2, column=3, padx=4, pady=4, sticky="w")

        tk.Button(
            edit_frame, text="Save Changes & Send Email", bg="#4CAF50", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, padx=16, pady=6, cursor="hand2", command=self.save_user_changes
        ).grid(row=2, column=4, columnspan=3, padx=8, pady=4)

    def generate_random_pass(self):
        pwd = "".join(random.choices(string.ascii_letters + string.digits, k=8))
        self.edit_pass_entry.delete(0, tk.END)
        self.edit_pass_entry.insert(0, pwd)

    def on_user_select(self, event):
        selected = self.user_tree.selection()
        if not selected:
            return
        vals = self.user_tree.item(selected[0])["values"]
        self.selected_user_id = vals[0]
        self.selected_user_data = {
            "code": vals[1], "name": vals[2], "email": vals[3], "role": vals[4]
        }
        self.sel_info_lbl.config(text=f"Editing: {vals[2]} ({vals[1]}) | Email: {vals[3]} | Role: {vals[4].upper()}")
        self.edit_batch_var.set(f"{vals[5]} | {vals[6]}")
        self.edit_pass_entry.delete(0, tk.END)
        self.edit_pass_entry.insert(0, vals[7])
        self.edit_access_var.set(vals[8])
        self.edit_fee_var.set(vals[9])

    def save_user_changes(self):
        if not self.selected_user_id:
            messagebox.showwarning("No Selection", "Please select a user row first.")
            return
        new_pass = self.edit_pass_entry.get().strip()
        if not new_pass or new_pass == "PENDING_SET":
            messagebox.showerror("Invalid Password", "Please set a valid password.")
            return

        cb_val = self.edit_batch_var.get()
        if " | " in cb_val:
            c_name, b_name = cb_val.split(" | ", 1)
        else:
            c_name, b_name = "General Foundation", "Batch-01"

        is_allowed = 1 if self.edit_access_var.get() == "Allowed" else 0
        fee_status = self.edit_fee_var.get()

        ok, msg = db.admin_update_user(self.selected_user_id, new_pass, is_allowed, fee_status, c_name, b_name)
        if ok:
            status_txt = f"ALLOWED ({c_name} - {b_name})" if is_allowed == 1 else "BLOCKED"
            mailer.send_credentials_email(
                self.selected_user_data["email"],
                self.selected_user_data["name"],
                self.selected_user_data["code"],
                self.selected_user_data["role"],
                new_pass,
                status_txt
            )
            messagebox.showinfo("Updated", f"{msg}\nEmail sent to {self.selected_user_data['email']}.")
            self.refresh_all()
        else:
            messagebox.showerror("Error", msg)

    # ---------------- TAB 2: ADD DIRECT USER ----------------
    def build_add_user_tab(self):
        form = tk.Frame(self.tab_add_user, bg="#ffffff", padx=40, pady=20)
        form.pack(anchor="center")

        fields = [
            ("Full Name:", "add_name"),
            ("Email Address:", "add_email"),
            ("Mobile Number (10 Digits):", "add_phone"),
            ("Assign Password:", "add_pass")
        ]
        self.add_entries = {}
        for idx, (label_txt, key) in enumerate(fields):
            tk.Label(form, text=label_txt, font=("Segoe UI", 10, "bold"), bg="#ffffff").grid(row=idx, column=0, sticky="w", pady=6)
            ent = tk.Entry(form, width=36, font=("Segoe UI", 10), bd=1, relief="solid")
            ent.grid(row=idx, column=1, padx=15, pady=6, ipady=4)
            self.add_entries[key] = ent

        tk.Label(form, text="Assign Course | Batch:", font=("Segoe UI", 10, "bold"), bg="#ffffff").grid(row=4, column=0, sticky="w", pady=6)
        self.add_batch_var = tk.StringVar()
        self.add_batch_cb = ttk.Combobox(form, textvariable=self.add_batch_var, values=self.get_batch_options(), state="readonly", width=34)
        self.add_batch_cb.grid(row=4, column=1, padx=15, pady=6)

        tk.Label(form, text="Role:", font=("Segoe UI", 10, "bold"), bg="#ffffff").grid(row=5, column=0, sticky="w", pady=6)
        self.add_role_var = tk.StringVar(value="student")
        ttk.Combobox(form, textvariable=self.add_role_var, values=["student", "trainer", "admin"], state="readonly", width=34).grid(row=5, column=1, padx=15, pady=6)

        tk.Label(form, text="Initial Fee Status:", font=("Segoe UI", 10, "bold"), bg="#ffffff").grid(row=6, column=0, sticky="w", pady=6)
        self.add_fee_var = tk.StringVar(value="Paid")
        ttk.Combobox(form, textvariable=self.add_fee_var, values=["Paid", "Pending"], state="readonly", width=34).grid(row=6, column=1, padx=15, pady=6)

        tk.Button(
            form, text="Create User & Send Credentials Email", bg="#4CAF50", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=20, pady=8, cursor="hand2", command=self.create_direct_user
        ).grid(row=7, column=0, columnspan=2, pady=15)

    def create_direct_user(self):
        name = self.add_entries["add_name"].get().strip()
        email = self.add_entries["add_email"].get().strip()
        phone = self.add_entries["add_phone"].get().strip()
        pwd = self.add_entries["add_pass"].get().strip()
        role = self.add_role_var.get()
        fee = self.add_fee_var.get()
        cb_val = self.add_batch_var.get()

        if not name or "@" not in email or len(phone) != 10 or not pwd or " | " not in cb_val:
            messagebox.showerror("Error", "All fields including Course | Batch are required.")
            return

        c_name, b_name = cb_val.split(" | ", 1)
        ok, msg = db.admin_add_direct_user(name, email, phone, role, pwd, fee, c_name, b_name)
        if ok:
            mailer.send_credentials_email(email, name, email, role, pwd, f"ALLOWED ({c_name} - {b_name})")
            messagebox.showinfo("Success", msg)
            for e in self.add_entries.values():
                e.delete(0, tk.END)
            self.refresh_all()
        else:
            messagebox.showerror("Error", msg)

    # ---------------- TAB 3: LMS CAPACITY ----------------
    def build_capacity_tab(self):
        box = tk.Frame(self.tab_capacity, bg="#ffffff", padx=40, pady=40)
        box.pack(anchor="center")

        self.cap_detail_lbl = tk.Label(box, text="", font=("Segoe UI", 13, "bold"), bg="#ffffff", fg="#2c3e50")
        self.cap_detail_lbl.pack(pady=10)

        tk.Label(box, text="Set Maximum Total LMS Capacity:", font=("Segoe UI", 10), bg="#ffffff").pack(pady=(15, 5))
        self.new_cap_entry = tk.Entry(box, font=("Segoe UI", 12), width=20, justify="center", bd=1, relief="solid")
        self.new_cap_entry.pack(ipady=5)

        tk.Button(
            box, text="Update LMS Capacity", bg="#4CAF50", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, padx=20, pady=8, cursor="hand2", command=self.update_capacity
        ).pack(pady=15)

    def update_capacity(self):
        val = self.new_cap_entry.get().strip()
        if not val.isdigit() or int(val) < 1:
            messagebox.showerror("Invalid Number", "Enter a valid positive integer.")
            return
        db.set_lms_capacity(int(val))
        messagebox.showinfo("Capacity Updated", f"Total LMS Capacity set to {val} users.")
        self.refresh_all()

    # ---------------- TAB 4: TRAINER MONTHLY HOURS ----------------
    def build_hours_tab(self):
        frame = tk.Frame(self.tab_hours, bg="#ffffff", padx=15, pady=15)
        frame.pack(fill="both", expand=True)

        cols = ("Trainer Name", "Course", "Batch", "Month (YYYY-MM)", "Classes", "Total Hours")
        self.hours_tree = ttk.Treeview(frame, columns=cols, show="headings", height=15)
        for c, w in zip(cols, [150, 160, 120, 120, 90, 110]):
            self.hours_tree.heading(c, text=c)
            self.hours_tree.column(c, width=w, anchor="center")
        self.hours_tree.pack(fill="both", expand=True)

    def refresh_all(self):
        opts = self.get_batch_options()
        self.edit_batch_cb["values"] = opts
        self.add_batch_cb["values"] = opts
        if opts and not self.add_batch_var.get():
            self.add_batch_var.set(opts[0])

        used, total = db.get_lms_capacity()
        self.cap_badge.config(text=f"Capacity: {used} / {total} Active Users")
        self.cap_detail_lbl.config(text=f"Currently Active Users: {used}  |  Maximum Allowed Capacity: {total}")

        for item in self.user_tree.get_children():
            self.user_tree.delete(item)
        for u in db.get_all_users():
            acc = "Allowed" if u["is_allowed"] == 1 else "Blocked"
            self.user_tree.insert("", "end", values=(
                u["id"], u["user_code"], u["name"], u["email"], u["role"],
                u["course_name"], u["batch_name"], u["password"], acc, u["fee_status"]
            ))

        for item in self.hours_tree.get_children():
            self.hours_tree.delete(item)
        for h in db.get_trainer_monthly_hours():
            self.hours_tree.insert("", "end", values=(
                h["trainer_name"], h["course_name"], h["batch_name"],
                h["month_year"], h["total_classes"], f"{h['total_hours']} hrs"
            ))