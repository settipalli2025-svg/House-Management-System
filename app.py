
from extra_modules import register_extra_routes
from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import os

app = Flask(__name__)

DATABASE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "house.db"
)


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# CREATE TABLES
def create_tables():

    conn = get_db()
    cursor = conn.cursor()
        # Create maintenance table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS maintenance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            cost REAL DEFAULT 0,
            maintenance_date TEXT NOT NULL,
            status TEXT DEFAULT 'Pending'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            date TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_name TEXT NOT NULL,
            assigned_to TEXT,
            status TEXT DEFAULT 'Pending'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_name TEXT NOT NULL,
            amount REAL NOT NULL,
            due_date TEXT,
            status TEXT DEFAULT 'Unpaid'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            category TEXT
        )
    """)

    # Create household profile table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS household_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            house_name TEXT NOT NULL,
            address TEXT,
            city TEXT,
            family_members INTEGER NOT NULL
        )
    """)
        # Create monthly budgets table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT NOT NULL UNIQUE,
            amount REAL NOT NULL
        )
    """)
        # Create family members table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            relationship TEXT NOT NULL
        )
    """)
        # Create shopping table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS shopping_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL DEFAULT 0,
            status TEXT DEFAULT 'Pending',
            added_date TEXT DEFAULT CURRENT_DATE
        )
    """)


    conn.commit()
    conn.close()


# HOME DASHBOARD
@app.route("/")
def home():

    conn = get_db()

    profile = conn.execute(
        "SELECT * FROM household_profile LIMIT 1"
    ).fetchone()
    

    conn.close()

    if profile is None:
        return redirect(url_for("setup"))


    conn = get_db()

    total_expenses = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses"
    ).fetchone()[0]

    pending_tasks = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE status = 'Pending'"
    ).fetchone()[0]

    unpaid_bills = conn.execute(
        "SELECT COUNT(*) FROM bills WHERE status = 'Unpaid'"
    ).fetchone()[0]

    low_stock = conn.execute(
        "SELECT COUNT(*) FROM inventory WHERE quantity <= 2"
    ).fetchone()[0]
    registered_members = conn.execute("""
        SELECT COUNT(*) FROM family_members
    """).fetchone()[0]
    maintenance_pending = conn.execute("""
        SELECT COUNT(*) FROM maintenance
        WHERE status = 'Pending'
    """).fetchone()[0]

    maintenance_cost = conn.execute("""
        SELECT COALESCE(SUM(cost), 0)
        FROM maintenance
    """).fetchone()[0]
    pending_shopping = conn.execute("""
        SELECT COUNT(*) FROM shopping_items
        WHERE status = 'Pending'
    """).fetchone()[0]

    shopping_spent = conn.execute("""
        SELECT COALESCE(SUM(price), 0)
        FROM shopping_items
        WHERE status = 'Purchased'
    """).fetchone()[0]
    upcoming_events = conn.execute(
    "SELECT COUNT(*) FROM household_events WHERE event_date >= date('now','localtime')"
    ).fetchone()[0]

    unpaid_utilities = conn.execute(
    "SELECT COUNT(*) FROM utilities WHERE status='Unpaid'"
    ).fetchone()[0]

    emergency_contacts_count = conn.execute(
    "SELECT COUNT(*) FROM emergency_contacts"
    ).fetchone()[0]

    expiring_documents = conn.execute(
    """SELECT COUNT(*) FROM household_documents
       WHERE expiry_date IS NOT NULL AND expiry_date <> ''
       AND expiry_date <= date('now','localtime')"""
).fetchone()[0]
    

    conn.close()

    return render_template(
        "index.html",
        upcoming_events=upcoming_events,
        unpaid_utilities=unpaid_utilities,
        emergency_contacts_count=emergency_contacts_count,
        expiring_documents=expiring_documents,
        pending_shopping=pending_shopping,
        shopping_spent=shopping_spent,
        maintenance_pending=maintenance_pending,
        maintenance_cost=maintenance_cost,
        registered_members=registered_members,
        profile=profile,
        total_expenses=total_expenses,
        pending_tasks=pending_tasks,
        unpaid_bills=unpaid_bills,
        low_stock=low_stock

    )


# EXPENSE MANAGEMENT PAGE
@app.route("/expenses")
def expenses():

    conn = get_db()

    records = conn.execute(
        "SELECT * FROM expenses ORDER BY id DESC"
    ).fetchall()

    total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "expenses.html",
        expenses=records,
        total=total
    )


# ADD EXPENSE
@app.route("/add_expense", methods=["POST"])
def add_expense():

    category = request.form["category"]
    amount = float(request.form["amount"])
    description = request.form["description"]
    date = request.form["date"]

    conn = get_db()

    conn.execute("""
        INSERT INTO expenses
        (category, amount, description, date)
        VALUES (?, ?, ?, ?)
    """, (category, amount, description, date))

    conn.commit()
    conn.close()

    return redirect(url_for("expenses"))


# DELETE EXPENSE
@app.route("/delete_expense/<int:id>", methods=["POST"])
def delete_expense(id):

    conn = get_db()

    conn.execute(
        "DELETE FROM expenses WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("expenses"))


# EDIT EXPENSE PAGE
@app.route("/edit_expense/<int:id>")
def edit_expense(id):

    conn = get_db()

    expense = conn.execute(
        "SELECT * FROM expenses WHERE id = ?",
        (id,)
    ).fetchone()

    conn.close()

    if expense is None:
        return "Expense not found", 404

    return render_template(
        "edit_expense.html",
        expense=expense
    )


# UPDATE EXPENSE
@app.route("/update_expense/<int:id>", methods=["POST"])
def update_expense(id):

    category = request.form["category"]
    amount = float(request.form["amount"])
    description = request.form["description"]
    date = request.form["date"]

    conn = get_db()

    conn.execute("""
        UPDATE expenses
        SET category = ?,
            amount = ?,
            description = ?,
            date = ?
        WHERE id = ?
    """, (category, amount, description, date, id))

    conn.commit()
    conn.close()

    return redirect(url_for("expenses"))

# =================================
# EXPENSE ANALYSIS
# =================================

@app.route("/expense_analysis")
def expense_analysis():

    conn = get_db()

    # Monthly expense analysis
    monthly_data = conn.execute("""
        SELECT
            strftime('%Y-%m', date) AS month,
            SUM(amount) AS total
        FROM expenses
        GROUP BY strftime('%Y-%m', date)
        ORDER BY month
    """).fetchall()

    # Category-wise expense analysis
    category_data = conn.execute("""
        SELECT
            category,
            SUM(amount) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
    """).fetchall()

    # Highest spending category
    highest_category = conn.execute("""
        SELECT category, SUM(amount) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
        LIMIT 1
    """).fetchone()

    conn.close()

    return render_template(
        "expense_analysis.html",
        monthly_data=monthly_data,
        category_data=category_data,
        highest_category=highest_category
    )


# ==============================
# TASK MANAGEMENT
# ==============================

# Display all tasks
@app.route("/tasks")
def tasks():

    conn = get_db()

    all_tasks = conn.execute(
        "SELECT * FROM tasks ORDER BY id DESC"
    ).fetchall()

    pending = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE status = 'Pending'"
    ).fetchone()[0]

    completed = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE status = 'Completed'"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "tasks.html",
        tasks=all_tasks,
        pending=pending,
        completed=completed
    )


# Add a new task
@app.route("/add_task", methods=["POST"])
def add_task():

    task_name = request.form["task_name"]
    assigned_to = request.form["assigned_to"]

    conn = get_db()

    conn.execute("""
        INSERT INTO tasks (task_name, assigned_to, status)
        VALUES (?, ?, 'Pending')
    """, (task_name, assigned_to))

    conn.commit()
    conn.close()

    return redirect(url_for("tasks"))


# Mark task as completed
@app.route("/complete_task/<int:id>", methods=["POST"])
def complete_task(id):

    conn = get_db()

    conn.execute("""
        UPDATE tasks
        SET status = 'Completed'
        WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect(url_for("tasks"))


# Delete a task
@app.route("/delete_task/<int:id>", methods=["POST"])
def delete_task(id):

    conn = get_db()

    conn.execute(
        "DELETE FROM tasks WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("tasks"))

# =================================
# BILL MANAGEMENT
# =================================

# Display all bills
@app.route("/bills")
def bills():

    conn = get_db()

    all_bills = conn.execute(
        "SELECT * FROM bills ORDER BY due_date ASC"
    ).fetchall()

    paid_count = conn.execute(
        "SELECT COUNT(*) FROM bills WHERE status = 'Paid'"
    ).fetchone()[0]

    unpaid_count = conn.execute(
        "SELECT COUNT(*) FROM bills WHERE status = 'Unpaid'"
    ).fetchone()[0]

    unpaid_total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM bills WHERE status = 'Unpaid'"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "bills.html",
        bills=all_bills,
        paid_count=paid_count,
        unpaid_count=unpaid_count,
        unpaid_total=unpaid_total
    )


# Add a new bill
@app.route("/add_bill", methods=["POST"])
def add_bill():

    bill_name = request.form["bill_name"]
    amount = float(request.form["amount"])
    due_date = request.form["due_date"]

    conn = get_db()

    conn.execute("""
        INSERT INTO bills (bill_name, amount, due_date, status)
        VALUES (?, ?, ?, 'Unpaid')
    """, (bill_name, amount, due_date))

    conn.commit()
    conn.close()

    return redirect(url_for("bills"))


# Mark bill as paid
@app.route("/pay_bill/<int:id>", methods=["POST"])
def pay_bill(id):

    conn = get_db()

    conn.execute("""
        UPDATE bills
        SET status = 'Paid'
        WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect(url_for("bills"))


# Delete a bill
@app.route("/delete_bill/<int:id>", methods=["POST"])
def delete_bill(id):

    conn = get_db()

    conn.execute(
        "DELETE FROM bills WHERE id = ?", (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("bills"))

# =================================
# INVENTORY MANAGEMENT
# =================================

# Display inventory
@app.route("/inventory")
def inventory():

    conn = get_db()

    items = conn.execute(
        "SELECT * FROM inventory ORDER BY id DESC"
    ).fetchall()

    total_items = conn.execute(
        "SELECT COUNT(*) FROM inventory"
    ).fetchone()[0]

    low_stock = conn.execute(
        "SELECT COUNT(*) FROM inventory WHERE quantity <= 2"
    ).fetchone()[0]
    

    conn.close()

    return render_template(
        "inventory.html",
        items=items,
        total_items=total_items,
        low_stock=low_stock
    )


# Add inventory item
@app.route("/add_inventory", methods=["POST"])
def add_inventory():

    item_name = request.form["item_name"].strip()
    quantity = int(request.form["quantity"])
    category = request.form["category"]

    if not item_name or quantity < 0:
        return "Invalid item details", 400

    conn = get_db()

    conn.execute("""
        INSERT INTO inventory (item_name, quantity, category)
        VALUES (?, ?, ?)
    """, (item_name, quantity, category))

    conn.commit()
    conn.close()

    return redirect(url_for("inventory"))


# Update inventory quantity
@app.route("/update_inventory/<int:id>", methods=["POST"])
def update_inventory(id):

    quantity = int(request.form["quantity"])

    if quantity < 0:
        return "Quantity cannot be negative", 400

    conn = get_db()

    conn.execute("""
        UPDATE inventory
        SET quantity = ?
        WHERE id = ?
    """, (quantity, id))

    conn.commit()
    conn.close()

    return redirect(url_for("inventory"))


# Delete inventory item
@app.route("/delete_inventory/<int:id>", methods=["POST"])
def delete_inventory(id):

    conn = get_db()

    conn.execute(
        "DELETE FROM inventory WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("inventory"))

# =================================
# HOUSEHOLD PROFILE SETUP
# =================================

@app.route("/setup", methods=["GET", "POST"])
def setup():

    conn = get_db()

    existing_profile = conn.execute(
        "SELECT * FROM household_profile LIMIT 1"
    ).fetchone()

    conn.close()

    if existing_profile is not None:
        return redirect(url_for("home"))

    if request.method == "POST":

        full_name = request.form["full_name"].strip()
        email = request.form["email"].strip()
        phone = request.form["phone"].strip()
        house_name = request.form["house_name"].strip()
        address = request.form["address"].strip()
        city = request.form["city"].strip()
        family_members = int(request.form["family_members"])

        if not full_name or not house_name or family_members < 1:
            return "Please enter valid profile details.", 400

        conn = get_db()

        conn.execute("""
            INSERT INTO household_profile
            (full_name, email, phone, house_name, address, city, family_members)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            full_name,
            email,
            phone,
            house_name,
            address,
            city,
            family_members
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("home"))

    return render_template("setup.html")


# =================================
# EDIT HOUSEHOLD PROFILE
# =================================

@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():

    conn = get_db()

    profile = conn.execute(
        "SELECT * FROM household_profile LIMIT 1"
    ).fetchone()

    if profile is None:
        conn.close()
        return redirect(url_for("setup"))

    if request.method == "POST":

        full_name = request.form["full_name"].strip()
        email = request.form["email"].strip()
        phone = request.form["phone"].strip()
        house_name = request.form["house_name"].strip()
        address = request.form["address"].strip()
        city = request.form["city"].strip()

        try:
            family_members = int(request.form["family_members"])
        except ValueError:
            conn.close()
            return "Invalid number of family members.", 400

        if not full_name or not house_name or family_members < 1:
            conn.close()
            return "Please enter valid profile details.", 400

        conn.execute("""
            UPDATE household_profile
            SET full_name = ?,
                email = ?,
                phone = ?,
                house_name = ?,
                address = ?,
                city = ?,
                family_members = ?
            WHERE id = ?
        """, (
            full_name,
            email,
            phone,
            house_name,
            address,
            city,
            family_members,
            profile["id"]
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("home"))

    conn.close()

    return render_template(
        "edit_profile.html",
        profile=profile
    )

# =================================
# MONTHLY BUDGET MANAGEMENT
# =================================

@app.route("/budgets")
def budgets():

    conn = get_db()

    budget_records = conn.execute("""
        SELECT
            budgets.id,
            budgets.month,
            budgets.amount,
            COALESCE(SUM(expenses.amount), 0) AS spent
        FROM budgets
        LEFT JOIN expenses
        ON strftime('%Y-%m', expenses.date) = budgets.month
        GROUP BY budgets.id
        ORDER BY budgets.month DESC
    """).fetchall()

    conn.close()

    return render_template(
        "budgets.html",
        budgets=budget_records
    )


# ADD OR UPDATE BUDGET
@app.route("/add_budget", methods=["POST"])
def add_budget():

    month = request.form["month"]
    amount = float(request.form["amount"])

    if amount <= 0:
        return "Budget must be greater than zero.", 400

    conn = get_db()

    conn.execute("""
        INSERT INTO budgets (month, amount)
        VALUES (?, ?)
        ON CONFLICT(month)
        DO UPDATE SET amount = excluded.amount
    """, (month, amount))

    conn.commit()
    conn.close()

    return redirect(url_for("budgets"))


# DELETE BUDGET
@app.route("/delete_budget/<int:id>", methods=["POST"])
def delete_budget(id):

    conn = get_db()

    conn.execute(
        "DELETE FROM budgets WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("budgets"))
# FAMILY MEMBERS MANAGEMENT

@app.route("/family_members")
def family_members():
    conn = get_db()

    members = conn.execute("""
        SELECT * FROM family_members
        ORDER BY name
    """).fetchall()

    conn.close()

    return render_template(
        "family_members.html",
        members=members,
        total_members=len(members)
    )


@app.route("/add_member", methods=["POST"])
def add_member():
    name = request.form["name"]
    age = request.form["age"]
    relationship = request.form["relationship"]

    conn = get_db()

    conn.execute("""
        INSERT INTO family_members (name, age, relationship)
        VALUES (?, ?, ?)
    """, (name, age if age else None, relationship))

    conn.commit()
    conn.close()

    return redirect(url_for("family_members"))


@app.route("/edit_member/<int:id>")
def edit_member(id):
    conn = get_db()

    member = conn.execute("""
        SELECT * FROM family_members WHERE id = ?
    """, (id,)).fetchone()

    conn.close()

    if member is None:
        return "Member not found", 404

    return render_template("edit_member.html", member=member)


@app.route("/update_member/<int:id>", methods=["POST"])
def update_member(id):
    name = request.form["name"]
    age = request.form["age"]
    relationship = request.form["relationship"]

    conn = get_db()

    conn.execute("""
        UPDATE family_members
        SET name = ?, age = ?, relationship = ?
        WHERE id = ?
    """, (name, age if age else None, relationship, id))

    conn.commit()
    conn.close()

    return redirect(url_for("family_members"))


@app.route("/delete_member/<int:id>", methods=["POST"])
def delete_member(id):
    conn = get_db()

    conn.execute("""
        DELETE FROM family_members WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect(url_for("family_members"))
# HOUSE MAINTENANCE MANAGEMENT

@app.route("/maintenance")
def maintenance():
    conn = get_db()

    records = conn.execute("""
        SELECT * FROM maintenance
        ORDER BY maintenance_date DESC
    """).fetchall()

    total_cost = conn.execute("""
        SELECT COALESCE(SUM(cost), 0)
        FROM maintenance
    """).fetchone()[0]

    pending_count = conn.execute("""
        SELECT COUNT(*) FROM maintenance
        WHERE status = 'Pending'
    """).fetchone()[0]

    conn.close()

    return render_template(
        "maintenance.html",
        records=records,
        total_cost=total_cost,
        pending_count=pending_count
    )


@app.route("/add_maintenance", methods=["POST"])
def add_maintenance():
    title = request.form["title"]
    category = request.form["category"]
    description = request.form["description"]
    cost = float(request.form["cost"] or 0)
    maintenance_date = request.form["maintenance_date"]

    if cost < 0:
        return "Cost cannot be negative.", 400

    conn = get_db()

    conn.execute("""
        INSERT INTO maintenance
        (title, category, description, cost, maintenance_date)
        VALUES (?, ?, ?, ?, ?)
    """, (title, category, description, cost, maintenance_date))

    conn.commit()
    conn.close()

    return redirect(url_for("maintenance"))


@app.route("/edit_maintenance/<int:id>")
def edit_maintenance(id):
    conn = get_db()

    record = conn.execute("""
        SELECT * FROM maintenance WHERE id = ?
    """, (id,)).fetchone()

    conn.close()

    if record is None:
        return "Maintenance record not found", 404

    return render_template("edit_maintenance.html", record=record)


@app.route("/update_maintenance/<int:id>", methods=["POST"])
def update_maintenance(id):
    title = request.form["title"]
    category = request.form["category"]
    description = request.form["description"]
    cost = float(request.form["cost"] or 0)
    maintenance_date = request.form["maintenance_date"]
    status = request.form["status"]

    if cost < 0:
        return "Cost cannot be negative.", 400

    if status not in ["Pending", "Ongoing", "Completed"]:
        return "Invalid maintenance status.", 400

    conn = get_db()

    conn.execute("""
        UPDATE maintenance
        SET title = ?, category = ?, description = ?,
            cost = ?, maintenance_date = ?, status = ?
        WHERE id = ?
    """, (
        title, category, description,
        cost, maintenance_date, status, id
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("maintenance"))


@app.route("/delete_maintenance/<int:id>", methods=["POST"])
def delete_maintenance(id):
    conn = get_db()

    conn.execute("""
        DELETE FROM maintenance WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect(url_for("maintenance"))
# GROCERY AND SHOPPING MANAGEMENT

@app.route("/shopping")
def shopping():
    conn = get_db()

    items = conn.execute("""
        SELECT * FROM shopping_items
        ORDER BY id DESC
    """).fetchall()

    pending_count = conn.execute("""
        SELECT COUNT(*) FROM shopping_items
        WHERE status = 'Pending'
    """).fetchone()[0]

    purchased_count = conn.execute("""
        SELECT COUNT(*) FROM shopping_items
        WHERE status = 'Purchased'
    """).fetchone()[0]

    total_spent = conn.execute("""
        SELECT COALESCE(SUM(price), 0)
        FROM shopping_items
        WHERE status = 'Purchased'
    """).fetchone()[0]

    conn.close()

    return render_template(
        "shopping.html",
        items=items,
        pending_count=pending_count,
        purchased_count=purchased_count,
        total_spent=total_spent
    )


@app.route("/add_shopping", methods=["POST"])
def add_shopping():
    item_name = request.form["item_name"]
    category = request.form["category"]
    quantity = int(request.form["quantity"])
    price = float(request.form["price"] or 0)

    if quantity <= 0 or price < 0:
        return "Invalid quantity or price.", 400

    conn = get_db()

    conn.execute("""
        INSERT INTO shopping_items
        (item_name, category, quantity, price)
        VALUES (?, ?, ?, ?)
    """, (item_name, category, quantity, price))

    conn.commit()
    conn.close()

    return redirect(url_for("shopping"))


@app.route("/edit_shopping/<int:id>")
def edit_shopping(id):
    conn = get_db()

    item = conn.execute("""
        SELECT * FROM shopping_items
        WHERE id = ?
    """, (id,)).fetchone()

    conn.close()

    if item is None:
        return "Shopping item not found", 404

    return render_template("edit_shopping.html", item=item)


@app.route("/update_shopping/<int:id>", methods=["POST"])
def update_shopping(id):
    item_name = request.form["item_name"]
    category = request.form["category"]
    quantity = int(request.form["quantity"])
    price = float(request.form["price"] or 0)
    status = request.form["status"]

    if quantity <= 0 or price < 0:
        return "Invalid quantity or price.", 400

    if status not in ["Pending", "Purchased"]:
        return "Invalid shopping status.", 400

    conn = get_db()

    conn.execute("""
        UPDATE shopping_items
        SET item_name = ?,
            category = ?,
            quantity = ?,
            price = ?,
            status = ?
        WHERE id = ?
    """, (item_name, category, quantity, price, status, id))

    conn.commit()
    conn.close()

    return redirect(url_for("shopping"))


@app.route("/delete_shopping/<int:id>", methods=["POST"])
def delete_shopping(id):
    conn = get_db()

    conn.execute("""
        DELETE FROM shopping_items
        WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect(url_for("shopping"))
register_extra_routes(app, get_db)


# START APPLICATION
if __name__ == "__main__":

    create_tables()

    print("House Management System Started!")

    app.run(host="0.0.0.0", port=5000, debug=True)
