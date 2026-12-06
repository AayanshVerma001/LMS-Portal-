import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import database as db


class TrainerAssessmentWindow(tk.Toplevel):
    def __init__(self, parent, course_name, batch_name):
        super().__init__(parent)
        self.course_name = course_name
        self.batch_name = batch_name
        self.title(f"Assessment Manager | {course_name} ({batch_name})")
        self.geometry("760x560")
        self.configure(bg="#ffffff")

        self.build_ui()
        self.refresh_questions()

    def build_ui(self):
        top = tk.Frame(self, bg="#0d47a1", height=50)
        top.pack(fill="x")
        top.pack_propagate(False)

        self.count_lbl = tk.Label(
            top, text=f"{self.batch_name} Questions: 0 / 30",
            font=("Segoe UI", 11, "bold"), fg="white", bg="#0d47a1"
        )
        self.count_lbl.pack(side="left", padx=15)

        tk.Button(
            top, text="Bulk Upload CSV (30 Qs)", bg="#4CAF50", fg="white", font=("Segoe UI", 9, "bold"),
            bd=0, padx=12, pady=4, command=self.bulk_upload_csv
        ).pack(side="right", padx=10, pady=10)

        tk.Button(
            top, text="Clear Batch Questions", bg="#c62828", fg="white", font=("Segoe UI", 9, "bold"),
            bd=0, padx=12, pady=4, command=self.clear_questions
        ).pack(side="right", padx=5, pady=10)

        form = tk.LabelFrame(self, text="Add Single MCQ Question", bg="#f9fbf9", font=("Segoe UI", 10, "bold"), padx=12, pady=8)
        form.pack(fill="x", padx=15, pady=10)

        tk.Label(form, text="Question:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=4)
        self.q_entry = tk.Entry(form, width=72, font=("Segoe UI", 10))
        self.q_entry.grid(row=0, column=1, columnspan=3, padx=6, pady=4)

        opts = [("Option A:", "a"), ("Option B:", "b"), ("Option C:", "c"), ("Option D:", "d")]
        self.opt_entries = {}
        for idx, (lbl, key) in enumerate(opts):
            r = 1 + (idx // 2)
            c = (idx % 2) * 2
            tk.Label(form, text=lbl, bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=r, column=c, sticky="w", pady=4)
            ent = tk.Entry(form, width=30, font=("Segoe UI", 9))
            ent.grid(row=r, column=c + 1, padx=6, pady=4)
            self.opt_entries[key] = ent

        tk.Label(form, text="Correct Option:", bg="#f9fbf9", font=("Segoe UI", 9, "bold")).grid(row=3, column=0, sticky="w", pady=6)
        self.correct_var = tk.StringVar(value="A")
        ttk.Combobox(form, textvariable=self.correct_var, values=["A", "B", "C", "D"], state="readonly", width=10).grid(row=3, column=1, sticky="w", padx=6)

        tk.Button(
            form, text="Save Question", bg="#4CAF50", fg="white", font=("Segoe UI", 9, "bold"),
            bd=0, padx=18, pady=5, command=self.save_single_question
        ).grid(row=3, column=3, sticky="e", padx=6)

        cols = ("#", "Question", "A", "B", "C", "D", "Ans")
        self.q_tree = ttk.Treeview(self, columns=cols, show="headings", height=11)
        for c, w in zip(cols, [35, 290, 90, 90, 90, 90, 45]):
            self.q_tree.heading(c, text=c)
            self.q_tree.column(c, width=w, anchor="center")
        self.q_tree.pack(fill="both", expand=True, padx=15, pady=(0, 12))

    def save_single_question(self):
        q = self.q_entry.get().strip()
        a = self.opt_entries["a"].get().strip()
        b = self.opt_entries["b"].get().strip()
        c = self.opt_entries["c"].get().strip()
        d = self.opt_entries["d"].get().strip()
        ans = self.correct_var.get()

        if not all([q, a, b, c, d]):
            messagebox.showerror("Error", "All fields are required.", parent=self)
            return

        ok, msg = db.add_question(self.course_name, self.batch_name, q, a, b, c, d, ans)
        if ok:
            self.q_entry.delete(0, tk.END)
            for e in self.opt_entries.values():
                e.delete(0, tk.END)
            self.refresh_questions()
        else:
            messagebox.showwarning("Limit Reached", msg, parent=self)

    def bulk_upload_csv(self):
        path = filedialog.askopenfilename(title="Select 30-Question CSV", filetypes=[("CSV Files", "*.csv")], parent=self)
        if not path:
            return
        added = 0
        with open(path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 6 and row[5].strip().upper() in ["A", "B", "C", "D"]:
                    ok, _ = db.add_question(
                        self.course_name, self.batch_name,
                        row[0].strip(), row[1].strip(), row[2].strip(), row[3].strip(), row[4].strip(), row[5].strip()
                    )
                    if ok:
                        added += 1
                    else:
                        break
        messagebox.showinfo("CSV Import Complete", f"{added} questions added to {self.batch_name}.", parent=self)
        self.refresh_questions()

    def clear_questions(self):
        if messagebox.askyesno("Confirm", f"Delete all questions for {self.batch_name}?", parent=self):
            db.clear_batch_questions(self.course_name, self.batch_name)
            self.refresh_questions()

    def refresh_questions(self):
        for i in self.q_tree.get_children():
            self.q_tree.delete(i)
        qs = db.get_questions_for_batch(self.course_name, self.batch_name)
        self.count_lbl.config(text=f"{self.course_name} ({self.batch_name}) Questions: {len(qs)} / 30")
        for idx, q in enumerate(qs, start=1):
            self.q_tree.insert("", "end", values=(
                idx, q["question_text"], q["opt_a"], q["opt_b"], q["opt_c"], q["opt_d"], q["correct_opt"]
            ))


class StudentExamWindow(tk.Toplevel):
    def __init__(self, parent, user, on_finish_callback):
        super().__init__(parent)
        self.user = user
        self.on_finish_callback = on_finish_callback
        self.course_name = user["course_name"]
        self.batch_name = user["batch_name"]
        self.questions = db.get_questions_for_batch(self.course_name, self.batch_name)
        self.answers = {}

        attempts_used = len(db.get_student_attempts(self.user["email"], self.course_name, self.batch_name))
        self.title(f"{self.course_name} ({self.batch_name}) Assessment | Attempt {attempts_used + 1} of 3")
        self.geometry("780x580")
        self.configure(bg="#ffffff")

        self.build_exam_ui()

    def build_exam_ui(self):
        top = tk.Frame(self, bg="#2c3e50", height=50)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(
            top, text=f"{self.course_name} ({self.batch_name}) - {len(self.questions)} Qs | Pass: 50%",
            font=("Segoe UI", 11, "bold"), fg="white", bg="#2c3e50"
        ).pack(side="left", padx=15)

        tk.Button(
            top, text="Submit Assessment", bg="#4CAF50", fg="white", font=("Segoe UI", 10, "bold"),
            bd=0, padx=16, pady=5, command=self.submit_exam
        ).pack(side="right", padx=15, pady=10)

        canvas = tk.Canvas(self, bg="#ffffff", highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg="#ffffff")

        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True, padx=15, pady=10)
        scrollbar.pack(side="right", fill="y")

        for idx, q in enumerate(self.questions, start=1):
            q_box = tk.Frame(scroll_frame, bg="#f9fbf9", bd=1, relief="groove", padx=12, pady=8)
            q_box.pack(fill="x", pady=6, ipadx=10)

            tk.Label(
                q_box, text=f"Q{idx}. {q['question_text']}", font=("Segoe UI", 10, "bold"),
                bg="#f9fbf9", wraplength=680, justify="left"
            ).pack(anchor="w", pady=(0, 5))

            var = tk.StringVar(value="")
            self.answers[q["id"]] = (var, q["correct_opt"])

            for opt_code, opt_key in [("A", "opt_a"), ("B", "opt_b"), ("C", "opt_c"), ("D", "opt_d")]:
                tk.Radiobutton(
                    q_box, text=f"{opt_code}) {q[opt_key]}", variable=var, value=opt_code,
                    bg="#f9fbf9", font=("Segoe UI", 9), anchor="w"
                ).pack(anchor="w", padx=15)

    def submit_exam(self):
        if not messagebox.askyesno("Confirm Submit", "Are you sure you want to submit?", parent=self):
            return

        score = 0
        total = len(self.questions)
        for q_id, (var, correct) in self.answers.items():
            if var.get() == correct:
                score += 1

        ok, pct_or_msg = db.save_attempt(self.user["email"], self.course_name, self.batch_name, score, total)
        if ok:
            status = "PASSED! Certificate Unlocked (if Fee is Paid)." if pct_or_msg >= 50 else "FAILED (< 50%)."
            messagebox.showinfo(
                "Assessment Result",
                f"Course: {self.course_name} ({self.batch_name})\nScore: {score} / {total}\nPercentage: {pct_or_msg}%\nStatus: {status}",
                parent=self
            )
            self.on_finish_callback()
            self.destroy()
        else:
            messagebox.showerror("Error", pct_or_msg, parent=self)