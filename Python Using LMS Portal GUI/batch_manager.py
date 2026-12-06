import tkinter as tk
from tkinter import ttk, messagebox
import database as db


class CourseBatchManagerWindow(tk.Toplevel):
    def __init__(self, parent, on_update_callback=None):
        super().__init__(parent)
        self.title("Lagviora Academy | Course & Batch Master Manager")
        self.geometry("680x480")
        self.configure(bg="#ffffff")
        self.on_update_callback = on_update_callback

        self.build_ui()
        self.refresh_batches()

    def build_ui(self):
        top = tk.Frame(self, bg="#1b5e20", height=50)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(
            top, text="Manage Courses & Separate Batches",
            font=("Segoe UI", 12, "bold"), fg="white", bg="#1b5e20"
        ).pack(side="left", padx=15)

        form = tk.LabelFrame(
            self, text="Create New Course Batch", bg="#f9fbf9",
            font=("Segoe UI", 10, "bold"), padx=15, pady=10
        )
        form.pack(fill="x", padx=15, pady=12)

        tk.Label(form, text="Course Name:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        self.course_entry = tk.Entry(form, width=28, font=("Segoe UI", 10))
        self.course_entry.grid(row=0, column=1, padx=8, pady=5)

        tk.Label(form, text="Batch Name / Timing:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", pady=5)
        self.batch_entry = tk.Entry(form, width=24, font=("Segoe UI", 10))
        self.batch_entry.grid(row=0, column=3, padx=8, pady=5)

        tk.Button(
            form, text="+ Add Course Batch", bg="#4CAF50", fg="white",
            font=("Segoe UI", 9, "bold"), bd=0, padx=16, pady=6, cursor="hand2", command=self.add_batch
        ).grid(row=1, column=0, columnspan=4, pady=8)

        cols = ("ID", "Course Name", "Batch Name", "Created At")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=12)
        for c, w in zip(cols, [50, 240, 210, 130]):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=15, pady=(0, 12))

    def add_batch(self):
        c_name = self.course_entry.get().strip()
        b_name = self.batch_entry.get().strip()
        if not c_name or not b_name:
            messagebox.showerror("Input Error", "Please enter both Course Name and Batch Name.", parent=self)
            return

        ok, msg = db.create_course_batch(c_name, b_name)
        if ok:
            messagebox.showinfo("Created", msg, parent=self)
            self.course_entry.delete(0, tk.END)
            self.batch_entry.delete(0, tk.END)
            self.refresh_batches()
            if self.on_update_callback:
                self.on_update_callback()
        else:
            messagebox.showerror("Duplicate / Error", msg, parent=self)

    def refresh_batches(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for b in db.get_all_batches():
            self.tree.insert("", "end", values=(b["id"], b["course_name"], b["batch_name"], b["created_at"]))