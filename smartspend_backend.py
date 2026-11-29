"""
SmartSpend - Student Expense & Budget Analyzer
Python beginner-friendly backend with CSV persistence and user-separated records.
"""
from pathlib import Path
import csv
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
USERS_FILE = DATA / "users.csv"
EXPENSES_FILE = DATA / "expenses.csv"
BUDGETS_FILE = DATA / "budgets.csv"
PLANS_FILE = DATA / "category_plans.csv"

FIELDS = {
    USERS_FILE: ["user_id", "name", "monthly_allowance", "created_at"],
    EXPENSES_FILE: ["expense_id", "user_id", "date", "category", "amount", "note"],
    BUDGETS_FILE: ["user_id", "month", "monthly_allowance", "budget_limit"],
    PLANS_FILE: ["user_id", "month", "category", "percentage", "planned_amount"]
}

def ensure_storage():
    DATA.mkdir(exist_ok=True)
    for path, headers in FIELDS.items():
        if not path.exists():
            with path.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(headers)

def rows(path):
    ensure_storage()
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def append_row(path, record):
    ensure_storage()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS[path])
        writer.writerow(record)

def get_user(user_id):
    return next((u for u in rows(USERS_FILE) if u["user_id"].lower() == user_id.lower()), None)

def create_or_update_user(user_id, name, allowance):
    allowance = validate_positive_number(allowance, "Allowance", allow_zero=True)
    existing = get_user(user_id)
    if existing:
        # Update profile details without deleting existing expenses.
        all_users = rows(USERS_FILE)
        for u in all_users:
            if u["user_id"].lower() == user_id.lower():
                u["name"] = name.strip()
                u["monthly_allowance"] = str(allowance)
        with USERS_FILE.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS[USERS_FILE])
            writer.writeheader()
            writer.writerows(all_users)
    else:
        append_row(USERS_FILE, {"user_id": user_id.strip(), "name": name.strip(),
                                "monthly_allowance": str(allowance),
                                "created_at": datetime.now().isoformat(timespec="seconds")})
    return get_user(user_id)

def validate_positive_number(value, label="Amount", allow_zero=False):
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a numeric value.")
    if n < 0 or (n == 0 and not allow_zero):
        raise ValueError(f"{label} must be {'zero or greater' if allow_zero else 'greater than zero'}.")
    return round(n, 2)

def add_expense(user_id, date, category, amount, note=""):
    if not get_user(user_id):
        raise ValueError("Select or create a user profile first.")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Date must use YYYY-MM-DD format.")
    if not category.strip():
        raise ValueError("Choose a category.")
    amount = validate_positive_number(amount, "Expense")
    expense_id = f"E{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    append_row(EXPENSES_FILE, {"expense_id": expense_id, "user_id": user_id,
                                "date": date, "category": category.strip().title(),
                                "amount": f"{amount:.2f}", "note": note.strip()})
    return expense_id

def expenses_for(user_id, month=None):
    items = [e for e in rows(EXPENSES_FILE) if e["user_id"].lower() == user_id.lower()]
    if month:
        items = [e for e in items if e["date"].startswith(month)]
    return items

def total_expenses(user_id, month=None):
    return round(sum(float(e["amount"]) for e in expenses_for(user_id, month)), 2)

def category_totals(user_id, month=None):
    totals = {}
    for e in expenses_for(user_id, month):
        totals[e["category"]] = totals.get(e["category"], 0.0) + float(e["amount"])
    return {k: round(v, 2) for k, v in totals.items()}

def save_budget(user_id, month, allowance, budget_limit=None):
    allowance = validate_positive_number(allowance, "Allowance", allow_zero=True)
    budget_limit = allowance if budget_limit is None else validate_positive_number(budget_limit, "Budget limit", allow_zero=True)
    all_budgets = rows(BUDGETS_FILE)
    all_budgets = [b for b in all_budgets if not (b["user_id"].lower() == user_id.lower() and b["month"] == month)]
    all_budgets.append({"user_id": user_id, "month": month, "monthly_allowance": str(allowance), "budget_limit": str(budget_limit)})
    with BUDGETS_FILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS[BUDGETS_FILE]); w.writeheader(); w.writerows(all_budgets)
    return budget_limit

def make_plan(user_id, month, allowance, priorities):
    """Priorities dict category -> percentage. Percentages must sum to 100."""
    allowance = validate_positive_number(allowance, "Allowance", allow_zero=True)
    percentages = {str(k).title(): float(v) for k, v in priorities.items()}
    if not percentages or any(p < 0 for p in percentages.values()):
        raise ValueError("Enter non-negative allocations for at least one category.")
    if round(sum(percentages.values()), 2) != 100:
        raise ValueError("Category allocation percentages must total exactly 100%.")
    all_plans = rows(PLANS_FILE)
    all_plans = [p for p in all_plans if not (p["user_id"].lower() == user_id.lower() and p["month"] == month)]
    newplans = []
    for category, percent in percentages.items():
        plan = {"user_id": user_id, "month": month, "category": category,
                "percentage": f"{percent:.2f}", "planned_amount": f"{allowance * percent / 100:.2f}"}
        newplans.append(plan)
    all_plans.extend(newplans)
    with PLANS_FILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS[PLANS_FILE]); w.writeheader(); w.writerows(all_plans)
    return newplans

def recommendations(user_id, month, allowance, plan=None):
    total = total_expenses(user_id, month)
    remaining = round(float(allowance) - total, 2)
    result = [f"Month-to-date spending: ₹{total:.2f}", f"Allowance remaining: ₹{remaining:.2f}"]
    if remaining < 0:
        result.append("Alert: spending is above the entered allowance. Review optional purchases.")
    elif float(allowance) and total >= float(allowance) * .8:
        result.append("Alert: 80% or more of the allowance has been used.")
    else:
        result.append("You're within the allowance so far. Continue recording expenses.")
    category = category_totals(user_id, month)
    if category:
        highest = max(category, key=category.get)
        result.append(f"Highest spending category so far: {highest} (₹{category[highest]:.2f}).")
    if plan:
        result.append("Use the saved category plan as a guide; actual spending may differ.")
    return result

def user_export(user_id, output_file):
    """Export only the selected user's expenses to a separate CSV."""
    data = expenses_for(user_id)
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS[EXPENSES_FILE]); w.writeheader(); w.writerows(data)
    return len(data)
