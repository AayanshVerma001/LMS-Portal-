import tkinter as tk
from tkinter import ttk, messagebox
import random

# Import other modules (Part 2, Part 3, Part 4, Part 5, Part 6)
import database as db
import mail_service as mailer
from admin_panel import AdminDashboard
from trainer_panel import TrainerDashboard
from student_panel import StudentDashboard


class LagvioraLMSApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Lagviora Academy | Learning Management System")
        self.root.geometry("980x680")
        self.root.configure(bg="#f4f7f6")
        self.root.resizable(False, False)

        # Initialize Database
        db.init_db()

        self.generated_otp = None
        self.verified_user = None

        self.setup_styles()
        self.build_header()
        self.build_auth_container()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#f4f7f6", borderwidth=0)
        style.configure("TNotebook.Tab", font=("Segoe UI", 11, "bold"), padding=[18, 8])
        style.map("TNotebook.Tab", background=[("selected", "#4CAF50")], foreground=[("selected", "white")])

    def build_header(self):
        header = tk.Frame(self.root, bg="#ffffff", height=65, bd=1, relief="solid")
        header.pack(fill="x")
        header.pack_propagate(False)

        title_lbl = tk.Label(
            header, text="Lagviora Academy LMS", font=("Segoe UI", 18, "bold"),
            fg="#4CAF50", bg="#ffffff"
        )
        title_lbl.pack(side="left", padx=25)

        used, total = db.get_lms_capacity()
        self.cap_lbl = tk.Label(
            header, text=f"LMS Capacity: {used} / {total} Active Users",
            font=("Segoe UI", 10, "bold"), bg="#e8f5e9", fg="#2e7d32", padx=12, pady=5
        )
        self.cap_lbl.pack(side="right", padx=25)

    def build_auth_container(self):
        self.main_frame = tk.Frame(self.root, bg="#f4f7f6")
        self.main_frame.pack(expand=True, fill="both", padx=40, pady=20)

        card = tk.Frame(self.main_frame, bg="#ffffff", bd=1, relief="groove", width=500, height=540)
        card.place(relx=0.5, rely=0.5, anchor="center")
        card.pack_propagate(False)

        notebook = ttk.Notebook(card)
        notebook.pack(expand=True, fill="both", padx=15, pady=15)

        self.login_tab = tk.Frame(notebook, bg="#ffffff")
        self.register_tab = tk.Frame(notebook, bg="#ffffff")

        notebook.add(self.login_tab, text="Sign In & OTP Login")
        notebook.add(self.register_tab, text="Request New Access")

        self.build_login_tab()
        self.build_register_tab()

    def build_login_tab(self):
        f = self.login_tab

        tk.Label(f, text="Select Role:", font=("Segoe UI", 10, "bold"), bg="#ffffff").pack(anchor="w", pady=(8, 2))
        self.role_var = tk.StringVar(value="student")
        role_cb = ttk.Combobox(f, textvariable=self.role_var, values=["student", "trainer", "admin"], state="readonly", font=("Segoe UI", 10))
        role_cb.pack(fill="x", ipady=4)

        tk.Label(f, text="User ID / Email:", font=("Segoe UI", 10, "bold"), bg="#ffffff").pack(anchor="w", pady=(8, 2))
        self.login_id_entry = tk.Entry(f, font=("Segoe UI", 10), bd=1, relief="solid")
        self.login_id_entry.pack(fill="x", ipady=5)

        tk.Label(f, text="Password (Assigned by Admin):", font=("Segoe UI", 10, "bold"), bg="#ffffff").pack(anchor="w", pady=(8, 2))
        self.login_pass_entry = tk.Entry(f, show="*", font=("Segoe UI", 10), bd=1, relief="solid")
        self.login_pass_entry.pack(fill="x", ipady=5)

        tk.Label(f, text="Registered Mobile Number (10 Digits):", font=("Segoe UI", 10, "bold"), bg="#ffffff").pack(anchor="w", pady=(8, 2))
        self.login_phone_entry = tk.Entry(f, font=("Segoe UI", 10), bd=1, relief="solid")
        self.login_phone_entry.pack(fill="x", ipady=5)

        self.send_otp_btn = tk.Button(
            f, text="Verify Credentials & Send OTP", bg="#4CAF50", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, cursor="hand2", command=self.step1_verify_and_send_otp
        )
        self.send_otp_btn.pack(fill="x", pady=(14, 5), ipady=7)

        # OTP Frame (Hidden until Step 1 succeeds)
        self.otp_frame = tk.Frame(f, bg="#f1f8e9", bd=1, relief="groove", padx=10, pady=8)
        tk.Label(self.otp_frame, text="Enter 6-Digit Mobile OTP:", font=("Segoe UI", 9, "bold"), bg="#f1f8e9").pack(anchor="w")
        self.otp_entry = tk.Entry(self.otp_frame, font=("Segoe UI", 11, "bold"), justify="center")
        self.otp_entry.pack(fill="x", pady=4, ipady=3)

        tk.Button(
            self.otp_frame, text="Verify OTP & Open Dashboard", bg="#2c3e50", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, cursor="hand2", command=self.step2_verify_otp
        ).pack(fill="x", ipady=5)

    def build_register_tab(self):
        f = self.register_tab

        tk.Label(f, text="Full Name:", font=("Segoe UI", 10, "bold"), bg="#ffffff").pack(anchor="w", pady=(10, 2))
        self.reg_name = tk.Entry(f, font=("Segoe UI", 10), bd=1, relief="solid")
        self.reg_name.pack(fill="x", ipady=5)

        tk.Label(f, text="Email Address (For Notifications):", font=("Segoe UI", 10, "bold"), bg="#ffffff").pack(anchor="w", pady=(10, 2))
        self.reg_email = tk.Entry(f, font=("Segoe UI", 10), bd=1, relief="solid")
        self.reg_email.pack(fill="x", ipady=5)

        tk.Label(f, text="Mobile Number (10 Digits):", font=("Segoe UI", 10, "bold"), bg="#ffffff").pack(anchor="w", pady=(10, 2))
        self.reg_phone = tk.Entry(f, font=("Segoe UI", 10), bd=1, relief="solid")
        self.reg_phone.pack(fill="x", ipady=5)

        tk.Label(f, text="Apply As:", font=("Segoe UI", 10, "bold"), bg="#ffffff").pack(anchor="w", pady=(10, 2))
        self.reg_role = tk.StringVar(value="student")
        ttk.Combobox(f, textvariable=self.reg_role, values=["student", "trainer"], state="readonly", font=("Segoe UI", 10)).pack(fill="x", ipady=4)

        tk.Button(
            f, text="Submit Access Request to Admin", bg="#4CAF50", fg="white",
            font=("Segoe UI", 10, "bold"), bd=0, cursor="hand2", command=self.submit_registration
        ).pack(fill="x", pady=(20, 5), ipady=8)

    def step1_verify_and_send_otp(self):
        role = self.role_var.get()
        uid = self.login_id_entry.get().strip()
        pwd = self.login_pass_entry.get().strip()
        phone = self.login_phone_entry.get().strip()

        if not uid or not pwd or len(phone) != 10 or not phone.isdigit():
            messagebox.showerror("Input Error", "Please enter valid User ID, Password, and 10-digit Mobile Number.")
            return

        status, user_or_msg = db.authenticate_user(role, uid, pwd, phone)
        if not status:
            messagebox.showerror("Access Denied", user_or_msg)
            return

        self.verified_user = user_or_msg
        self.generated_otp = str(random.randint(100000, 999999))

        # Trigger Email OTP notification
        mailer.send_otp_email(self.verified_user["email"], self.verified_user["name"], self.generated_otp)

        self.otp_frame.pack(fill="x", pady=(8, 0))
        messagebox.showinfo("OTP Sent", f"OTP sent to Mobile +91-{phone} & Email.\n\n[Demo OTP: {self.generated_otp}]")

    def step2_verify_otp(self):
        entered = self.otp_entry.get().strip()
        if entered == self.generated_otp and self.verified_user:
            self.main_frame.destroy()
            role = self.verified_user["role"]
            if role == "admin":
                AdminDashboard(self.root, self.verified_user, self.logout)
            elif role == "trainer":
                TrainerDashboard(self.root, self.verified_user, self.logout)
            else:
                StudentDashboard(self.root, self.verified_user, self.logout)
        else:
            messagebox.showerror("Invalid OTP", "The 6-digit OTP you entered is incorrect.")

    def submit_registration(self):
        name = self.reg_name.get().strip()
        email = self.reg_email.get().strip()
        phone = self.reg_phone.get().strip()
        role = self.reg_role.get()

        if not name or "@" not in email or len(phone) != 10 or not phone.isdigit():
            messagebox.showerror("Validation Error", "Please fill all fields accurately.")
            return

        ok, msg = db.create_access_request(name, email, phone, role)
        if ok:
            messagebox.showinfo("Request Sent", "Your request has been sent to Admin. You will receive your password via Email once approved.")
            self.reg_name.delete(0, tk.END)
            self.reg_email.delete(0, tk.END)
            self.reg_phone.delete(0, tk.END)
        else:
            messagebox.showerror("Error", msg)

    def logout(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.generated_otp = None
        self.verified_user = None
        self.build_header()
        self.build_auth_container()


if __name__ == "__main__":
    root = tk.Tk()
    app = LagvioraLMSApp(root)
    root.mainloop()