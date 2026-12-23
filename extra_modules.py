import sqlite3
from flask import render_template, request, redirect, url_for, flash

def register_extra_routes(app, get_db):
    """Register five optional household modules and create only their new tables."""
    def init_tables():
        conn = get_db()
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS household_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, event_type TEXT, event_date TEXT NOT NULL,
            notes TEXT
        );
        CREATE TABLE IF NOT EXISTS utilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            utility_type TEXT NOT NULL, provider TEXT, amount REAL NOT NULL DEFAULT 0,
            due_date TEXT, status TEXT NOT NULL DEFAULT 'Unpaid', notes TEXT
        );
        CREATE TABLE IF NOT EXISTS emergency_contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, relationship TEXT, phone TEXT NOT NULL,
            email TEXT, notes TEXT
        );
        CREATE TABLE IF NOT EXISTS household_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_name TEXT NOT NULL, category TEXT, holder_name TEXT,
            issue_date TEXT, expiry_date TEXT, notes TEXT
        );
        """)
        conn.commit()
        conn.close()

    init_tables()

    def rows(sql, params=()):
        conn = get_db()
        result = conn.execute(sql, params).fetchall()
        conn.close()
        return result

    def execute(sql, params=()):
        conn = get_db()
        conn.execute(sql, params)
        conn.commit()
        conn.close()

    @app.route("/calendar", methods=["GET", "POST"])
    def household_calendar():
        if request.method == "POST":
            execute("INSERT INTO household_events(title,event_type,event_date,notes) VALUES(?,?,?,?)",
                    (request.form["title"], request.form.get("event_type"), request.form["event_date"], request.form.get("notes")))
            return redirect(url_for("household_calendar"))
        return render_template("calendar.html", events=rows("SELECT * FROM household_events ORDER BY event_date"))

    @app.route("/calendar/delete/<int:item_id>", methods=["POST"])
    def delete_calendar_event(item_id):
        execute("DELETE FROM household_events WHERE id=?", (item_id,))
        return redirect(url_for("household_calendar"))

    @app.route("/utilities", methods=["GET", "POST"])
    def utilities():
        if request.method == "POST":
            execute("INSERT INTO utilities(utility_type,provider,amount,due_date,status,notes) VALUES(?,?,?,?,?,?)",
                    (request.form["utility_type"], request.form.get("provider"), request.form["amount"],
                     request.form.get("due_date"), request.form.get("status", "Unpaid"), request.form.get("notes")))
            return redirect(url_for("utilities"))
        return render_template("utilities.html", items=rows("SELECT * FROM utilities ORDER BY due_date"))

    @app.route("/utilities/pay/<int:item_id>", methods=["POST"])
    def pay_utility(item_id):
        execute("UPDATE utilities SET status='Paid' WHERE id=?", (item_id,))
        return redirect(url_for("utilities"))

    @app.route("/utilities/delete/<int:item_id>", methods=["POST"])
    def delete_utility(item_id):
        execute("DELETE FROM utilities WHERE id=?", (item_id,))
        return redirect(url_for("utilities"))

    @app.route("/contacts", methods=["GET", "POST"])
    def emergency_contacts():
        if request.method == "POST":
            execute("INSERT INTO emergency_contacts(name,relationship,phone,email,notes) VALUES(?,?,?,?,?)",
                    (request.form["name"], request.form.get("relationship"), request.form["phone"],
                     request.form.get("email"), request.form.get("notes")))
            return redirect(url_for("emergency_contacts"))
        return render_template("contacts.html", contacts=rows("SELECT * FROM emergency_contacts ORDER BY name"))

    @app.route("/contacts/delete/<int:item_id>", methods=["POST"])
    def delete_emergency_contact(item_id):
        execute("DELETE FROM emergency_contacts WHERE id=?", (item_id,))
        return redirect(url_for("emergency_contacts"))

    @app.route("/documents", methods=["GET", "POST"])
    def household_documents():
        if request.method == "POST":
            execute("""INSERT INTO household_documents(document_name,category,holder_name,issue_date,expiry_date,notes)
                       VALUES(?,?,?,?,?,?)""",
                    (request.form["document_name"], request.form.get("category"), request.form.get("holder_name"),
                     request.form.get("issue_date"), request.form.get("expiry_date"), request.form.get("notes")))
            return redirect(url_for("household_documents"))
        return render_template("documents.html", documents=rows("SELECT * FROM household_documents ORDER BY expiry_date"))

    @app.route("/documents/delete/<int:item_id>", methods=["POST"])
    def delete_household_document(item_id):
        execute("DELETE FROM household_documents WHERE id=?", (item_id,))
        return redirect(url_for("household_documents"))

    @app.route("/reports")
    def household_reports():
        conn = get_db()
        # These reports intentionally use the tables created by this add-on.
        utility_total = conn.execute("SELECT COALESCE(SUM(amount),0) FROM utilities").fetchone()[0]
        utility_unpaid = conn.execute("SELECT COUNT(*) FROM utilities WHERE status='Unpaid'").fetchone()[0]
        event_count = conn.execute("SELECT COUNT(*) FROM household_events").fetchone()[0]
        document_count = conn.execute("SELECT COUNT(*) FROM household_documents").fetchone()[0]
        conn.close()
        return render_template("reports.html", utility_total=utility_total,
                               utility_unpaid=utility_unpaid, event_count=event_count,
                               document_count=document_count)
