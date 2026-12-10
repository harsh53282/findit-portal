from flask import Flask, render_template, request, redirect, session
import os
import sqlite3

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")

# Database connection
def get_db_connection():
    db_path = os.environ.get("DATABASE_PATH", "database.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


# Create database tables
def create_table():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS lost_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT,
            category TEXT,
            location TEXT,
            date TEXT,
            description TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS found_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT,
            category TEXT,
            location TEXT,
            date TEXT,
            description TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS claim_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT,
            email TEXT,
            contact TEXT,
            item_name TEXT,
            message TEXT
        )
    """)

    # Add status column to claim requests
    try:
        conn.execute("""
            ALTER TABLE claim_requests
            ADD COLUMN status TEXT DEFAULT 'Pending'
        """)
    except sqlite3.OperationalError:
        pass



    conn.commit()
    conn.close()


# Home page

@app.route("/")
def home():

    conn = get_db_connection()

    lost_count = conn.execute(
        "SELECT COUNT(*) FROM lost_items"
    ).fetchone()[0]

    found_count = conn.execute(
        "SELECT COUNT(*) FROM found_items"
    ).fetchone()[0]

    claim_count = conn.execute(
        "SELECT COUNT(*) FROM claim_requests"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "index.html",
        lost_count=lost_count,
        found_count=found_count,
        claim_count=claim_count
    )


# Lost item page
@app.route("/report-lost", methods=["GET", "POST"])
def report_lost():

    if request.method == "POST":

        item_name = request.form["item_name"]
        category = request.form["category"]
        location = request.form["location"]
        date = request.form["date"]
        description = request.form["description"]

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO lost_items
            (item_name, category, location, date, description)
            VALUES (?, ?, ?, ?, ?)
        """, (item_name, category, location, date, description))

        conn.commit()
        conn.close()

        return "Lost Report Saved Successfully!"

    return render_template("report_lost.html")


# Found item page
@app.route("/report-found", methods=["GET", "POST"])
def report_found():

    if request.method == "POST":

        item_name = request.form["item_name"]
        category = request.form["category"]
        location = request.form["location"]
        date = request.form["date"]
        description = request.form["description"]

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO found_items
            (item_name, category, location, date, description)
            VALUES (?, ?, ?, ?, ?)
        """, (item_name, category, location, date, description))

        conn.commit()
        conn.close()

        return "Found Report Saved Successfully!"

    return render_template("report_found.html")

# View all reports
@app.route("/view-reports")
def view_reports():

    conn = get_db_connection()

    lost_items = conn.execute(
        "SELECT * FROM lost_items ORDER BY id DESC"
    ).fetchall()

    found_items = conn.execute(
        "SELECT * FROM found_items ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "view_reports.html",
        lost_items=lost_items,
        found_items=found_items
    )

# Search items
@app.route("/search", methods=["GET", "POST"])
def search():

    results = []
    keyword = ""

    if request.method == "POST":
        keyword = request.form["keyword"]

        conn = get_db_connection()

        lost_items = conn.execute("""
            SELECT *, 'Lost' AS status
            FROM lost_items
            WHERE item_name LIKE ?
        """, ('%' + keyword + '%',)).fetchall()

        found_items = conn.execute("""
            SELECT *, 'Found' AS status
            FROM found_items
            WHERE item_name LIKE ?
        """, ('%' + keyword + '%',)).fetchall()

        results = list(lost_items) + list(found_items)

        conn.close()

    return render_template(
        "search.html",
        results=results,
        keyword=keyword
    )

# Claim request page
@app.route("/claim-item", methods=["GET", "POST"])
def claim_item():

    if request.method == "POST":

        student_name = request.form["student_name"]
        email = request.form["email"]
        contact = request.form["contact"]
        item_name = request.form["item_name"]
        message = request.form["message"]

        conn = get_db_connection()

      
        conn.execute("""
            INSERT INTO claim_requests
            (student_name, email, contact, item_name, message, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            student_name,
            email,
            contact,
            item_name,
            message,
            "Pending"
        ))


        conn.commit()
        conn.close()

        return "Claim Request Submitted Successfully!"

    return render_template("claim_item.html")

# Admin Login

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if (username == os.environ.get("ADMIN_USERNAME")
    and password == os.environ.get("ADMIN_PASSWORD")):

            session["admin_logged_in"] = True

            return redirect("/admin-dashboard")

        else:
            return "Invalid Username or Password!"

    return render_template("admin_login.html")


# Admin Dashboard

@app.route("/admin-dashboard")
def admin_dashboard():

    if not session.get("admin_logged_in"):
        return redirect("/admin-login")

    conn = get_db_connection()

    lost_items = conn.execute(
        "SELECT * FROM lost_items ORDER BY id DESC"
    ).fetchall()

    found_items = conn.execute(
        "SELECT * FROM found_items ORDER BY id DESC"
    ).fetchall()

    claims = conn.execute(
        "SELECT * FROM claim_requests ORDER BY id DESC"
    ).fetchall()

    lost_count = len(lost_items)
    found_count = len(found_items)
    claim_count = len(claims)

    conn.close()

    return render_template(
        "admin_dashboard.html",
        lost_items=lost_items,
        found_items=found_items,
        claims=claims,
        lost_count=lost_count,
        found_count=found_count,
        claim_count=claim_count
    )


# Update claim status
@app.route("/update-claim/<int:claim_id>/<status>")
def update_claim(claim_id, status):

    if not session.get("admin_logged_in"):
        return redirect("/admin-login")

    if status not in ["Approved", "Rejected"]:
        return "Invalid Status!"

    conn = get_db_connection()

    conn.execute("""
        UPDATE claim_requests
        SET status = ?
        WHERE id = ?
    """, (status, claim_id))

    conn.commit()
    conn.close()

    return redirect("/admin-dashboard")

@app.route("/track-claim", methods=["GET", "POST"])
def track_claim():

    claims = []

    if request.method == "POST":
        email = request.form["email"]

        conn = get_db_connection()

        claims = conn.execute("""
            SELECT * FROM claim_requests
            WHERE email = ?
            ORDER BY id DESC
        """, (email,)).fetchall()

        conn.close()

    return render_template("track_claim.html", claims=claims)

# Delete Lost or Found Report
@app.route("/delete-report/<report_type>/<int:report_id>")
def delete_report(report_type, report_id):

    if not session.get("admin_logged_in"):
        return redirect("/admin-login")

    if report_type == "lost":
        table_name = "lost_items"
    elif report_type == "found":
        table_name = "found_items"
    else:
        return "Invalid Report Type!"

    conn = get_db_connection()

    conn.execute(
        f"DELETE FROM {table_name} WHERE id = ?",
        (report_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/admin-dashboard")

@app.route("/edit-report/<report_type>/<int:report_id>", methods=["GET", "POST"])
def edit_report(report_type, report_id):

    if not session.get("admin_logged_in"):
        return redirect("/admin-login")

    if report_type == "lost":
        table_name = "lost_items"
    elif report_type == "found":
        table_name = "found_items"
    else:
        return "Invalid Report Type!"

    conn = get_db_connection()

    item = conn.execute(
        f"SELECT * FROM {table_name} WHERE id = ?",
        (report_id,)
    ).fetchone()

    if item is None:
        conn.close()
        return "Report Not Found!"

    if request.method == "POST":
        item_name = request.form["item_name"]
        category = request.form["category"]
        location = request.form["location"]
        date = request.form["date"]
        description = request.form["description"]

        conn.execute(f"""
            UPDATE {table_name}
            SET item_name = ?, category = ?, location = ?,
                date = ?, description = ?
            WHERE id = ?
        """, (
            item_name, category, location,
            date, description, report_id
        ))

        conn.commit()
        conn.close()

        return redirect("/admin-dashboard")

    conn.close()

    return render_template("edit_report.html", item=item)


# Credits Page
@app.route("/credits")
def credits():
    return render_template("credits.html")


# Run application
create_table()

if __name__ == "__main__":
    app.run(debug=True)


    
