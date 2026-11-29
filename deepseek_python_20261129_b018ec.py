# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from datetime import datetime
import csv, os

# ================== قاعدة البيانات ==================
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fivem_roster.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        discord_id TEXT UNIQUE NOT NULL,
        discord_name TEXT NOT NULL,
        real_name TEXT,
        rank TEXT,
        department TEXT,
        hired_by TEXT,
        hire_date TEXT,
        status TEXT DEFAULT 'نشط',
        notes TEXT
    )""")
    conn.commit()
    conn.close()

# ================== إضافة موظف ==================
def add_member():
    did = entry_did.get().strip()
    dname = entry_dname.get().strip()
    if not did or not dname:
        messagebox.showwarning("تنبيه", "Discord ID واسم الديسكورد مطلوبان")
        return
    if not did.isdigit() or len(did) < 17:
        messagebox.showerror("خطأ", "Discord ID يجب أن يكون أرقاماً (17-19 رقم)")
        return
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""INSERT INTO members
            (discord_id, discord_name, real_name, rank, department,
             hired_by, hire_date, notes)
            VALUES (?,?,?,?,?,?,?,?)""",
            (did, dname, entry_real.get(), combo_rank.get(),
             entry_dept.get(), entry_by.get(),
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             entry_notes.get()))
        conn.commit()
        conn.close()
        load_data()
        clear_fields()
        messagebox.showinfo("تم ✅", f"تم توظيف {dname} بنجاح")
    except sqlite3.IntegrityError:
        messagebox.showerror("خطأ", "هذا Discord ID مسجل مسبقاً")

# ================== تحميل البيانات ==================
def load_data(search=""):
    for row in tree.get_children():
        tree.delete(row)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if search:
        c.execute("""SELECT id, discord_id, discord_name, real_name, rank,
                     department, hired_by, hire_date, status, notes
                     FROM members
                     WHERE discord_id LIKE ? OR discord_name LIKE ? OR real_name LIKE ?""",
            (f"%{search}%", f"%{search}%", f"%{search}%"))
    else:
        c.execute("""SELECT id, discord_id, discord_name, real_name, rank,
                     department, hired_by, hire_date, status, notes
                     FROM members ORDER BY id DESC""")
    rows = c.fetchall()
    conn.close()
    for r in rows:
        tree.insert("", "end", values=r)
    label_count.config(text=f"عدد المسجلين: {len(rows)}")

# ================== حذف ==================
def delete_selected():
    sel = tree.selection()
    if not sel:
        messagebox.showwarning("تنبيه", "اختر سجلاً أولاً")
        return
    if not messagebox.askyesno("تأكيد", "هل تريد حذف السجل؟"):
        return
    gid = tree.item(sel[0])["values"][0]
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM members WHERE id=?", (gid,))
    conn.commit(); conn.close()
    load_data()

# ================== تفريغ ==================
def clear_fields():
    for e in (entry_did, entry_dname, entry_real, entry_dept, entry_by, entry_notes):
        e.delete(0, tk.END)

# ================== تصدير CSV ==================
def export_csv():
    path = filedialog.asksaveasfilename(defaultextension=".csv",
        filetypes=[("CSV", "*.csv")], initialfile="fivem_roster.csv")
    if not path: return
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM members")
    rows = c.fetchall()
    conn.close()
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ID","معرّف ديسكورد","اسم الديسكورد","الاسم الحقيقي",
                    "الرتبة","القسم","وظّفه","تاريخ التوظيف","الحالة","ملاحظات"])
        w.writerows(rows)
    messagebox.showinfo("تم", "تم التصدير بنجاح")

def search():
    load_data(entry_search.get().strip())

# ================== الواجهة ==================
root = tk.Tk()
root.title("نظام سجل أمن المنشآت - FiveM")
root.geometry("1250x720")
root.configure(bg="#0f172a")

style = ttk.Style()
style.theme_use("clam")
style.configure("TLabel", background="#0f172a", foreground="#e2e8f0", font=("Arial", 11))
style.configure("Treeview", font=("Arial", 10), rowheight=26,
                background="#1e293b", foreground="white", fieldbackground="#1e293b")
style.configure("Treeview.Heading", font=("Arial", 10, "bold"),
                background="#334155", foreground="white")

tk.Label(root, text="🛡️ نظام سجل أمن المنشآت - FiveM",
         bg="#0f172a", fg="#38bdf8", font=("Arial", 18, "bold")).pack(pady=10)

# نموذج الإدخال
frm = tk.Frame(root, bg="#0f172a")
frm.pack(padx=15, pady=5, fill="x")

fields = [
    ("معرّف ديسكورد", None),
    ("اسم الديسكورد", None),
    ("الاسم الحقيقي", None),
    ("الرتبة", ["قائد", "نائب قائد", "عقيد", "رائد", "نقيب", "ملازم", "عضو"]),
    ("القسم", None),
    ("وظّفه (ID)", None),
    ("ملاحظات", None),
]

widgets = {}
for i, (label, opts) in enumerate(fields):
    r, c = divmod(i, 4)
    ttk.Label(frm, text=label).grid(row=r*2, column=c*2, padx=8, pady=4, sticky="e")
    if opts:
        w = ttk.Combobox(frm, values=opts, width=22)
        w.current(0)
    else:
        w = tk.Entry(frm, width=24, font=("Arial", 10),
                     bg="#1e293b", fg="white", insertbackground="white", relief="flat")
    w.grid(row=r*2+1, column=c*2, padx=8, pady=4)
    widgets[label] = w

entry_did   = widgets["معرّف ديسكورد"]
entry_dname = widgets["اسم الديسكورد"]
entry_real  = widgets["الاسم الحقيقي"]
combo_rank  = widgets["الرتبة"]
entry_dept  = widgets["القسم"]
entry_by    = widgets["وظّفه (ID)"]
entry_notes = widgets["ملاحظات"]

# الأزرار
btns = tk.Frame(root, bg="#0f172a")
btns.pack(pady=10)
btn_style = dict(fg="white", relief="flat", font=("Arial", 10, "bold"), width=16)

tk.Button(btns, text="➕ توظيف", bg="#22c55e", command=add_member, **btn_style).pack(side="right", padx=5)
tk.Button(btns, text="🗑 حذف", bg="#ef4444", command=delete_selected, **btn_style).pack(side="right", padx=5)
tk.Button(btns, text="🔄 تحديث", bg="#3b82f6", command=load_data, **btn_style).pack(side="right", padx=5)
tk.Button(btns, text="📤 تصدير CSV", bg="#a855f7", command=export_csv, **btn_style).pack(side="right", padx=5)
tk.Button(btns, text="🧹 تفريغ", bg="#64748b", command=clear_fields, **btn_style).pack(side="right", padx=5)

# البحث
search_frm = tk.Frame(root, bg="#0f172a")
search_frm.pack(pady=5)
tk.Label(search_frm, text="🔍 بحث:", bg="#0f172a", fg="white",
         font=("Arial", 11)).pack(side="right", padx=5)
entry_search = tk.Entry(search_frm, width=35, font=("Arial", 10),
                        bg="#1e293b", fg="white", insertbackground="white", relief="flat")
entry_search.pack(side="right", padx=5)
entry_search.bind("<Return>", lambda e: search())
tk.Button(search_frm, text="بحث", bg="#3b82f6", fg="white", relief="flat",
          command=search, width=10).pack(side="right", padx=5)

# الجدول
cols = ("المعرف","معرّف ديسكورد","اسم الديسكورد","الاسم الحقيقي","الرتبة",
        "القسم","وظّفه","تاريخ التوظيف","الحالة","ملاحظات")
widths = [50,130,140,140,100,100,120,150,80,150]
tree = ttk.Treeview(root, columns=cols, show="headings", height=15)
for c, w in zip(cols, widths):
    tree.heading(c, text=c)
    tree.column(c, width=w, anchor="center")
tree.pack(fill="both", expand=True, padx=15, pady=10)

label_count = tk.Label(root, text="عدد المسجلين: 0", bg="#0f172a",
                       fg="#38bdf8", font=("Arial", 11, "bold"))
label_count.pack(pady=5)

init_db()
load_data()
root.mainloop()