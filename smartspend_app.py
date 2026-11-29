import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from smartspend_backend import *

ensure_storage()
root = tk.Tk()
root.title("SmartSpend | Student Budget Analyzer")
root.geometry("900x650")
root.configure(bg="#f3f6fb")
active_user = None

def set_user():
    uid, name, allowance = id_entry.get().strip(), name_entry.get().strip(), allowance_entry.get().strip()
    if not uid or not name:
        messagebox.showerror("Profile", "Enter user ID and name.")
        return
    try:
        user = create_or_update_user(uid, name, allowance)
        global active_user
        active_user = user
        profile_status.config(text=f"Active profile: {user['name']} ({user['user_id']})")
        refresh()
        messagebox.showinfo("Profile saved", "Profile loaded/saved. Existing expense history is retained.")
    except ValueError as e:
        messagebox.showerror("Invalid input", str(e))

def save_expense():
    if not active_user:
        messagebox.showwarning("Profile required", "Create/select a profile first.")
        return
    try:
        add_expense(active_user["user_id"], date_entry.get(), category_var.get(), amount_entry.get(), note_entry.get())
        refresh()
        messagebox.showinfo("Saved", "Expense saved to CSV.")
    except ValueError as e:
        messagebox.showerror("Invalid expense", str(e))

def refresh():
    if not active_user: return
    month = date.today().strftime("%Y-%m")
    for row in tree.get_children(): tree.delete(row)
    for e in expenses_for(active_user["user_id"], month):
        tree.insert("", "end", values=(e["date"], e["category"], e["amount"], e["note"]))
    allowance = float(active_user["monthly_allowance"] or 0)
    spent = total_expenses(active_user["user_id"], month)
    total_label.config(text=f"Spent this month: ₹{spent:.2f}   |   Remaining: ₹{allowance-spent:.2f}")
    rec_box.delete("1.0", "end")
    for r in recommendations(active_user["user_id"], month, allowance):
        rec_box.insert("end", "• " + r + "\n")

def create_plan():
    if not active_user:
        messagebox.showwarning("Profile required", "Load a profile first.")
        return
    try:
        cats = ["Food", "Travel", "Study", "Entertainment", "Savings", "Other"]
        vals = [float(plan_entries[c].get()) for c in cats]
        month = date.today().strftime("%Y-%m")
        plan = make_plan(active_user["user_id"], month, float(active_user["monthly_allowance"]), dict(zip(cats, vals)))
        messagebox.showinfo("Budget plan", "\n".join(f"{p['category']}: {p['percentage']}% = ₹{p['planned_amount']}" for p in plan))
    except Exception as e:
        messagebox.showerror("Budget plan", str(e))

style = ttk.Style(); style.theme_use("clam")
style.configure("TLabel", background="#f3f6fb", font=("Segoe UI", 10))
style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=6)
style.configure("Treeview", rowheight=25)
tk.Label(root, text="SmartSpend", font=("Segoe UI", 24, "bold"), bg="#f3f6fb", fg="#203864").pack(pady=(12,0))
tk.Label(root, text="Student Expense & Budget Analyzer", font=("Segoe UI", 11), bg="#f3f6fb", fg="#4a5568").pack()
profile = ttk.LabelFrame(root, text="User profile", padding=10); profile.pack(fill="x", padx=15, pady=10)
id_entry = ttk.Entry(profile, width=18); name_entry = ttk.Entry(profile, width=20); allowance_entry = ttk.Entry(profile, width=14)
for label, widget, col in [("User ID",id_entry,0),("Name",name_entry,1),("Monthly allowance ₹",allowance_entry,2)]:
    ttk.Label(profile,text=label).grid(row=0,column=col,padx=4,sticky="w")
    widget.grid(row=1,column=col,padx=4)
ttk.Button(profile,text="Load / Save Profile",command=set_user).grid(row=1,column=3,padx=8)
profile_status = ttk.Label(profile,text="No active profile"); profile_status.grid(row=2,column=0,columnspan=4,sticky="w",pady=5)

expense = ttk.LabelFrame(root,text="Add expense",padding=10); expense.pack(fill="x", padx=15,pady=5)
date_entry=ttk.Entry(expense,width=15); date_entry.insert(0,date.today().isoformat())
category_var=tk.StringVar(value="Food"); category_box=ttk.Combobox(expense,textvariable=category_var,values=["Food","Travel","Study","Entertainment","Savings","Other"],state="readonly",width=16)
amount_entry=ttk.Entry(expense,width=14); note_entry=ttk.Entry(expense,width=28)
for i,(label,widget) in enumerate([("Date (YYYY-MM-DD)",date_entry),("Category",category_box),("Amount ₹",amount_entry),("Note",note_entry)]):
    ttk.Label(expense,text=label).grid(row=0,column=i,padx=4,sticky="w"); widget.grid(row=1,column=i,padx=4)
ttk.Button(expense,text="Save Expense",command=save_expense).grid(row=1,column=4,padx=8)

summary = ttk.Label(root,text="Spent this month: —",font=("Segoe UI",12,"bold")); summary.pack(pady=5)
total_label=summary
table_frame=ttk.Frame(root); table_frame.pack(fill="both",expand=True,padx=15,pady=5)
tree=ttk.Treeview(table_frame,columns=("Date","Category","Amount","Note"),show="headings")
for c,w in [("Date",110),("Category",140),("Amount",100),("Note",350)]:
    tree.heading(c,text=c); tree.column(c,width=w)
tree.pack(fill="both",expand=True)
bottom=ttk.Frame(root); bottom.pack(fill="x",padx=15,pady=5)
rec_box=tk.Text(bottom,height=4,width=60,font=("Segoe UI",10)); rec_box.pack(side="left",fill="x",expand=True)
plan_frame=ttk.LabelFrame(bottom,text="Monthly allocation % (must total 100)",padding=6); plan_frame.pack(side="right",padx=8)
plan_entries={}
for idx,cat in enumerate(["Food","Travel","Study","Entertainment","Savings","Other"]):
    ttk.Label(plan_frame,text=cat).grid(row=idx,column=0,sticky="w")
    e=ttk.Entry(plan_frame,width=6); e.insert(0,""); e.grid(row=idx,column=1,padx=2); plan_entries[cat]=e
ttk.Button(plan_frame,text="Generate Plan",command=create_plan).grid(row=6,column=0,columnspan=2,pady=4)
root.mainloop()
