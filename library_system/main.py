import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta

BOOKS_FILE = "books.csv"
TRANSACTIONS_FILE = "transactions.csv"
BORROW_DAYS_LIMIT = 14
FINE_PER_DAY = 5.0  # Daily overdue fine rate

DEFAULT_BOOKS = [
    {"book_id": "101", "title": "The Great Gatsby", "author": "F. Scott Fitzgerald", "total_copies": "3", "available_copies": "3"},
    {"book_id": "102", "title": "Clean Code", "author": "Robert C. Martin", "total_copies": "2", "available_copies": "2"},
    {"book_id": "103", "title": "To Kill a Mockingbird", "author": "Harper Lee", "total_copies": "4", "available_copies": "4"},
    {"book_id": "104", "title": "Introduction to Algorithms", "author": "Thomas H. Cormen", "total_copies": "1", "available_copies": "1"},
]

# ==================== DATA STORAGE LAYER ====================

def init_storage():
    if not os.path.exists(BOOKS_FILE) or os.path.getsize(BOOKS_FILE) == 0:
        with open(BOOKS_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["book_id", "title", "author", "total_copies", "available_copies"])
            writer.writeheader()
            writer.writerows(DEFAULT_BOOKS)

    if not os.path.exists(TRANSACTIONS_FILE) or os.path.getsize(TRANSACTIONS_FILE) == 0:
        with open(TRANSACTIONS_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["trans_id", "book_id", "student_id", "issue_date", "due_date", "return_date", "fine_paid", "status"])
            writer.writeheader()

def load_books():
    if not os.path.exists(BOOKS_FILE):
        return []
    with open(BOOKS_FILE, mode="r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def save_books(books):
    with open(BOOKS_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["book_id", "title", "author", "total_copies", "available_copies"])
        writer.writeheader()
        writer.writerows(books)

def load_transactions():
    if not os.path.exists(TRANSACTIONS_FILE):
        return []
    with open(TRANSACTIONS_FILE, mode="r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def save_transactions(transactions):
    with open(TRANSACTIONS_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["trans_id", "book_id", "student_id", "issue_date", "due_date", "return_date", "fine_paid", "status"])
        writer.writeheader()
        writer.writerows(transactions)

# ==================== GUI APPLICATION ====================

class LibraryProApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Campus Library Management System (Enterprise Edition)")
        self.geometry("980x640")
        self.minsize(880, 560)

        # UI Styling
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.configure_styles()

        # Top KPI Summary Cards
        self.setup_kpi_dashboard()

        # Tab Navigation
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(5, 12))

        self.tab_catalog = ttk.Frame(self.notebook)
        self.tab_issue = ttk.Frame(self.notebook)
        self.tab_return = ttk.Frame(self.notebook)
        self.tab_logs = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_catalog, text=" 📚 Book Inventory ")
        self.notebook.add(self.tab_issue, text=" 📥 Issue Desk ")
        self.notebook.add(self.tab_return, text=" 📤 Return & Fines ")
        self.notebook.add(self.tab_logs, text=" 📊 Audit Logs & Reports ")

        self.setup_catalog_tab()
        self.setup_issue_tab()
        self.setup_return_tab()
        self.setup_logs_tab()

        self.refresh_all()

    def configure_styles(self):
        self.style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        self.style.configure("Treeview", font=("Segoe UI", 9), rowheight=24)
        self.style.configure("KPI.TLabel", font=("Segoe UI", 16, "bold"), foreground="#0066cc")
        self.style.configure("KPITitle.TLabel", font=("Segoe UI", 8), foreground="#555555")

    # ---------------- KPI DASHBOARD ----------------
    def setup_kpi_dashboard(self):
        kpi_frame = ttk.LabelFrame(self, text=" System Overview ", padding=8)
        kpi_frame.pack(fill="x", padx=12, pady=(10, 5))

        self.kpi_total_titles = self.create_kpi_card(kpi_frame, "Total Titles", 0)
        self.kpi_total_books = self.create_kpi_card(kpi_frame, "Total Stock", 1)
        self.kpi_active_loans = self.create_kpi_card(kpi_frame, "Active Loans", 2)
        self.kpi_overdue = self.create_kpi_card(kpi_frame, "Overdue Returns", 3)
        self.kpi_fines = self.create_kpi_card(kpi_frame, "Fines Collected", 4)

        for col in range(5):
            kpi_frame.columnconfigure(col, weight=1)

    def create_kpi_card(self, parent, title, col):
        card = ttk.Frame(parent, relief="groove", padding=6)
        card.grid(row=0, column=col, padx=5, sticky="nsew")
        val_lbl = ttk.Label(card, text="0", style="KPI.TLabel", anchor="center")
        val_lbl.pack()
        title_lbl = ttk.Label(card, text=title, style="KPITitle.TLabel", anchor="center")
        title_lbl.pack()
        return val_lbl

    # ---------------- 1. CATALOG & INVENTORY TAB ----------------
    def setup_catalog_tab(self):
        toolbar = ttk.Frame(self.tab_catalog)
        toolbar.pack(fill="x", padx=10, pady=8)

        ttk.Label(toolbar, text="Search:").pack(side="left", padx=(0, 5))
        self.search_var = tk.StringVar()
        
        # Uses trace_add for modern Python / Tk 9+ compatibility
        self.search_var.trace_add("write", lambda *args: self.filter_catalog())
        ttk.Entry(toolbar, textvariable=self.search_var, width=28).pack(side="left", padx=5)

        ttk.Button(toolbar, text="➕ Add New Book", command=self.open_add_book_modal).pack(side="right", padx=5)
        ttk.Button(toolbar, text="🗑️ Delete Selected", command=self.delete_selected_book).pack(side="right", padx=5)

        cols = ("book_id", "title", "author", "total_copies", "available_copies", "status")
        self.tree_books = ttk.Treeview(self.tab_catalog, columns=cols, show="headings", selectmode="browse")
        
        self.tree_books.heading("book_id", text="Book ID")
        self.tree_books.heading("title", text="Title")
        self.tree_books.heading("author", text="Author")
        self.tree_books.heading("total_copies", text="Total Copies")
        self.tree_books.heading("available_copies", text="Available")
        self.tree_books.heading("status", text="Stock Status")

        self.tree_books.column("book_id", width=80, anchor="center")
        self.tree_books.column("title", width=280)
        self.tree_books.column("author", width=200)
        self.tree_books.column("total_copies", width=90, anchor="center")
        self.tree_books.column("available_copies", width=90, anchor="center")
        self.tree_books.column("status", width=110, anchor="center")

        self.tree_books.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def open_add_book_modal(self):
        modal = tk.Toplevel(self)
        modal.title("Add New Book")
        modal.geometry("380x280")
        modal.resizable(False, False)
        modal.grab_set()

        frame = ttk.Frame(modal, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Book ID:").grid(row=0, column=0, sticky="w", pady=5)
        ent_id = ttk.Entry(frame, width=24)
        ent_id.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Title:").grid(row=1, column=0, sticky="w", pady=5)
        ent_title = ttk.Entry(frame, width=24)
        ent_title.grid(row=1, column=1, pady=5)

        ttk.Label(frame, text="Author:").grid(row=2, column=0, sticky="w", pady=5)
        ent_author = ttk.Entry(frame, width=24)
        ent_author.grid(row=2, column=1, pady=5)

        ttk.Label(frame, text="Total Copies:").grid(row=3, column=0, sticky="w", pady=5)
        ent_copies = ttk.Entry(frame, width=24)
        ent_copies.grid(row=3, column=1, pady=5)
        ent_copies.insert(0, "1")

        def save_new_book():
            b_id = ent_id.get().strip()
            title = ent_title.get().strip()
            author = ent_author.get().strip()
            copies = ent_copies.get().strip()

            if not b_id or not title or not author or not copies:
                messagebox.showerror("Error", "All fields are required.", parent=modal)
                return
            if not copies.isdigit() or int(copies) <= 0:
                messagebox.showerror("Error", "Total copies must be a positive integer.", parent=modal)
                return

            books = load_books()
            if any(b["book_id"].lower() == b_id.lower() for b in books):
                messagebox.showerror("Error", f"Book ID '{b_id}' already exists.", parent=modal)
                return

            books.append({
                "book_id": b_id,
                "title": title,
                "author": author,
                "total_copies": str(copies),
                "available_copies": str(copies)
            })
            save_books(books)
            self.refresh_all()
            modal.destroy()
            messagebox.showinfo("Success", f"'{title}' added successfully!")

        ttk.Button(frame, text="Save Book", command=save_new_book).grid(row=4, column=1, pady=15, sticky="w")

    def delete_selected_book(self):
        selected = self.tree_books.selection()
        if not selected:
            messagebox.showwarning("Select Book", "Please select a book row from the table to delete.")
            return

        book_id = self.tree_books.item(selected[0])["values"][0]
        transactions = load_transactions()
        if any(t["book_id"] == str(book_id) and t["status"] == "Issued" for t in transactions):
            messagebox.showerror("Blocked", "Cannot delete a book that is currently loaned out to students.")
            return

        if messagebox.askyesno("Confirm", f"Are you sure you want to permanently delete Book ID '{book_id}'?"):
            books = [b for b in load_books() if b["book_id"] != str(book_id)]
            save_books(books)
            self.refresh_all()

    # ---------------- 2. ISSUE DESK TAB ----------------
    def setup_issue_tab(self):
        container = ttk.LabelFrame(self.tab_issue, text=" Issue Book to Student ", padding=20)
        container.pack(fill="x", padx=40, pady=30)

        ttk.Label(container, text="Book ID:").grid(row=0, column=0, sticky="w", pady=10)
        self.issue_book_id = ttk.Entry(container, width=28)
        self.issue_book_id.grid(row=0, column=1, pady=10, padx=10)

        ttk.Label(container, text="Student / Roll No:").grid(row=1, column=0, sticky="w", pady=10)
        self.issue_student_id = ttk.Entry(container, width=28)
        self.issue_student_id.grid(row=1, column=1, pady=10, padx=10)

        ttk.Label(container, text=f"Loan Duration: {BORROW_DAYS_LIMIT} Days (₹{FINE_PER_DAY:.0f}/day overdue)", foreground="#666666").grid(row=2, column=1, sticky="w", pady=5, padx=10)

        ttk.Button(container, text="Confirm Issue", command=self.handle_issue).grid(row=3, column=1, sticky="w", pady=15, padx=10)

    def handle_issue(self):
        b_id = self.issue_book_id.get().strip()
        s_id = self.issue_student_id.get().strip()

        if not b_id or not s_id:
            messagebox.showerror("Missing Data", "Please specify both Book ID and Student ID.")
            return

        books = load_books()
        target = next((b for b in books if b["book_id"] == b_id), None)

        if not target:
            messagebox.showerror("Not Found", f"No catalog record found for Book ID: '{b_id}'")
            return

        if int(target["available_copies"]) <= 0:
            messagebox.showwarning("Out of Stock", f"All copies of '{target['title']}' are currently on loan.")
            return

        target["available_copies"] = str(int(target["available_copies"]) - 1)
        save_books(books)

        transactions = load_transactions()
        now = datetime.now()
        due = now + timedelta(days=BORROW_DAYS_LIMIT)

        new_trans = {
            "trans_id": f"TRX{len(transactions) + 1001}",
            "book_id": b_id,
            "student_id": s_id,
            "issue_date": now.strftime("%Y-%m-%d"),
            "due_date": due.strftime("%Y-%m-%d"),
            "return_date": "-",
            "fine_paid": "0.00",
            "status": "Issued"
        }
        transactions.append(new_trans)
        save_transactions(transactions)

        messagebox.showinfo("Book Issued", f"Success! '{target['title']}' issued to {s_id}.\nDue by: {new_trans['due_date']}")
        self.issue_book_id.delete(0, tk.END)
        self.issue_student_id.delete(0, tk.END)
        self.refresh_all()

    # ---------------- 3. RETURN & FINES TAB ----------------
    def setup_return_tab(self):
        box = ttk.LabelFrame(self.tab_return, text=" Process Return & Collect Overdue Fines ", padding=20)
        box.pack(fill="x", padx=40, pady=30)

        ttk.Label(box, text="Transaction ID or Book ID:").grid(row=0, column=0, sticky="w", pady=10)
        self.return_query_entry = ttk.Entry(box, width=28)
        self.return_query_entry.grid(row=0, column=1, pady=10, padx=10)

        ttk.Button(box, text="Calculate Fine & Return", command=self.handle_return).grid(row=0, column=2, padx=10)

        self.lbl_fine_info = ttk.Label(box, text="Enter an active Transaction or Book ID to verify fines.", font=("Segoe UI", 10))
        self.lbl_fine_info.grid(row=1, column=0, columnspan=3, sticky="w", pady=15)

    def handle_return(self):
        query = self.return_query_entry.get().strip()
        if not query:
            messagebox.showerror("Error", "Please enter a Transaction ID or Book ID.")
            return

        transactions = load_transactions()
        active = next((t for t in transactions if (t["trans_id"].lower() == query.lower() or t["book_id"].lower() == query.lower()) and t["status"] == "Issued"), None)

        if not active:
            messagebox.showwarning("Not Found", f"No active loan record found matching '{query}'.")
            return

        due_date = datetime.strptime(active["due_date"], "%Y-%m-%d")
        today = datetime.now()
        overdue_days = (today - due_date).days
        fine_amount = max(0, overdue_days) * FINE_PER_DAY

        summary = (
            f"Transaction ID: {active['trans_id']}\n"
            f"Book ID: {active['book_id']}\n"
            f"Student ID: {active['student_id']}\n"
            f"Issue Date: {active['issue_date']}\n"
            f"Due Date: {active['due_date']}\n"
            f"Days Overdue: {max(0, overdue_days)}\n"
            f"Total Overdue Fine: ₹{fine_amount:.2f}\n\n"
            f"Confirm return and record fine settlement?"
        )

        if messagebox.askyesno("Process Return", summary):
            active["return_date"] = today.strftime("%Y-%m-%d")
            active["fine_paid"] = f"{fine_amount:.2f}"
            active["status"] = "Returned"
            save_transactions(transactions)

            # Restock book inventory
            books = load_books()
            for b in books:
                if b["book_id"] == active["book_id"]:
                    b["available_copies"] = str(int(b["available_copies"]) + 1)
                    break
            save_books(books)

            self.lbl_fine_info.config(text=f"Last Return: {active['trans_id']} | Fine Settled: ₹{fine_amount:.2f}")
            self.return_query_entry.delete(0, tk.END)
            self.refresh_all()

    # ---------------- 4. AUDIT LOGS & REPORTS ----------------
    def setup_logs_tab(self):
        filter_bar = ttk.Frame(self.tab_logs)
        filter_bar.pack(fill="x", padx=10, pady=8)

        ttk.Label(filter_bar, text="Filter Status:").pack(side="left", padx=5)
        self.status_filter = ttk.Combobox(filter_bar, values=["All", "Issued (Active)", "Overdue Only", "Returned"], state="readonly", width=16)
        self.status_filter.set("All")
        self.status_filter.pack(side="left", padx=5)
        self.status_filter.bind("<<ComboboxSelected>>", lambda e: self.populate_logs())

        ttk.Button(filter_bar, text="📑 Export Audit Report (.txt)", command=self.export_audit_report).pack(side="right", padx=5)

        cols = ("trans_id", "book_id", "student_id", "issue_date", "due_date", "return_date", "fine_paid", "status")
        self.tree_logs = ttk.Treeview(self.tab_logs, columns=cols, show="headings", selectmode="browse")

        self.tree_logs.heading("trans_id", text="Trans ID")
        self.tree_logs.heading("book_id", text="Book ID")
        self.tree_logs.heading("student_id", text="Student ID")
        self.tree_logs.heading("issue_date", text="Issue Date")
        self.tree_logs.heading("due_date", text="Due Date")
        self.tree_logs.heading("return_date", text="Return Date")
        self.tree_logs.heading("fine_paid", text="Fine (₹)")
        self.tree_logs.heading("status", text="Status")

        for c in cols:
            self.tree_logs.column(c, width=105, anchor="center")

        # Color row highlights
        self.tree_logs.tag_configure("OVERDUE", background="#ffe6e6", foreground="#990000")
        self.tree_logs.tag_configure("RETURNED", background="#f0f9f0", foreground="#006600")

        self.tree_logs.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def export_audit_report(self):
        transactions = load_transactions()
        if not transactions:
            messagebox.showinfo("Empty", "No transactions to export.")
            return

        file_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if not file_path:
            return

        total_fines = sum(float(t.get("fine_paid", 0)) for t in transactions)
        active_count = sum(1 for t in transactions if t["status"] == "Issued")

        with open(file_path, "w", encoding="utf-8") as f:
            f.write("===============================================================\n")
            f.write("            CAMPUS LIBRARY MANAGEMENT AUDIT REPORT            \n")
            f.write(f"            Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("===============================================================\n\n")
            f.write(f"Total Transactions Logged : {len(transactions)}\n")
            f.write(f"Currently Active Loans    : {active_count}\n")
            f.write(f"Total Revenue from Fines  : ₹{total_fines:.2f}\n\n")
            f.write("---------------------------------------------------------------\n")
            f.write(f"{'Trans ID':<10} {'Book ID':<10} {'Student':<12} {'Due Date':<12} {'Fine':<8} {'Status'}\n")
            f.write("---------------------------------------------------------------\n")
            for t in transactions:
                f.write(f"{t['trans_id']:<10} {t['book_id']:<10} {t['student_id']:<12} {t['due_date']:<12} ₹{float(t['fine_paid']):<7.2f} {t['status']}\n")

        messagebox.showinfo("Exported", f"Audit report successfully saved to:\n{file_path}")

    # ---------------- REFRESH & AGGREGATIONS ----------------
    def filter_catalog(self):
        query = self.search_var.get().strip().lower()
        self.tree_books.delete(*self.tree_books.get_children())
        for b in load_books():
            if query in b["book_id"].lower() or query in b["title"].lower() or query in b["author"].lower():
                avail = int(b["available_copies"])
                status_txt = "Available" if avail > 0 else "Out of Stock"
                self.tree_books.insert("", "end", values=(
                    b["book_id"], b["title"], b["author"], b["total_copies"], b["available_copies"], status_txt
                ))

    def populate_logs(self):
        f_mode = self.status_filter.get()
        self.tree_logs.delete(*self.tree_logs.get_children())
        today = datetime.now()

        for t in reversed(load_transactions()):
            due = datetime.strptime(t["due_date"], "%Y-%m-%d")
            is_overdue = t["status"] == "Issued" and today > due

            if f_mode == "Issued (Active)" and t["status"] != "Issued":
                continue
            if f_mode == "Returned" and t["status"] != "Returned":
                continue
            if f_mode == "Overdue Only" and not is_overdue:
                continue

            tag = "OVERDUE" if is_overdue else ("RETURNED" if t["status"] == "Returned" else "")
            display_status = "OVERDUE" if is_overdue else t["status"]

            self.tree_logs.insert("", "end", values=(
                t["trans_id"], t["book_id"], t["student_id"],
                t["issue_date"], t["due_date"], t["return_date"],
                t["fine_paid"], display_status
            ), tags=(tag,) if tag else ())

    def update_kpis(self):
        books = load_books()
        transactions = load_transactions()
        today = datetime.now()

        total_titles = len(books)
        total_stock = sum(int(b.get("total_copies", 0)) for b in books)
        active_loans = sum(1 for t in transactions if t["status"] == "Issued")
        overdues = sum(1 for t in transactions if t["status"] == "Issued" and today > datetime.strptime(t["due_date"], "%Y-%m-%d"))
        total_fine = sum(float(t.get("fine_paid", 0)) for t in transactions)

        self.kpi_total_titles.config(text=str(total_titles))
        self.kpi_total_books.config(text=str(total_stock))
        self.kpi_active_loans.config(text=str(active_loans))
        self.kpi_overdue.config(text=str(overdues), foreground="#cc0000" if overdues > 0 else "#0066cc")
        self.kpi_fines.config(text=f"₹{total_fine:.0f}")

    def refresh_all(self):
        self.filter_catalog()
        self.populate_logs()
        self.update_kpis()

if __name__ == "__main__":
    init_storage()
    app = LibraryProApp()
    app.mainloop()