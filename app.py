#!/usr/bin/env python3
"""
Student Result Management System (SKASC)
Vishnu D. — B.Sc. Computer Science, Sri Krishna Arts and Science College

Resume project: student registration, marks entry and result processing
modules with data validation and secure admin login; CRUD operations,
relational database design and dynamic page functionality.

Stack (this implementation): HTML5, CSS3, JavaScript frontend +
Python 3 standard library backend (no pip installs needed) + SQLite
for local run. A MySQL schema is provided in database/schema.sql
(the resume stack is PHP/MySQL/JavaScript/HTML/CSS; the schema and
SQL here mirror that design and port directly to MySQL).

Run:  python3 app.py        ->  http://localhost:5000
Demo admin login: admin / admin123
"""
import hashlib
import html
import os
import secrets
import sqlite3
import urllib.parse
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "database", "results.db")
PORT = int(os.environ.get("PORT", "5000"))
SESSIONS = {}  # token -> username (demo in-memory sessions)

ADMIN_USER = "admin"
# sha256("admin123") — demo credential, change before real use
ADMIN_PASS_HASH = hashlib.sha256(b"admin123").hexdigest()

PASS_MARK = 40  # minimum marks per subject to pass


# ---------------------------------------------------------------- database
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            register_no TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            max_marks INTEGER NOT NULL DEFAULT 100
        );
        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
            marks_obtained REAL NOT NULL,
            UNIQUE(student_id, subject_id)
        );
        """
    )
    if conn.execute("SELECT COUNT(*) FROM subjects").fetchone()[0] == 0:
        seed(conn)
    conn.commit()
    conn.close()


def seed(conn):
    subjects = [
        ("CS101", "Programming in Python", 100),
        ("CS102", "Data Structures", 100),
        ("CS103", "Database Management Systems", 100),
        ("CS104", "Web Technology", 100),
        ("CS105", "Operating Systems", 100),
    ]
    conn.executemany("INSERT INTO subjects(code,name,max_marks) VALUES(?,?,?)", subjects)
    students = [
        ("23BCS001", "Arun Kumar", "III B.Sc. CS - A", "arun@example.com", "9876543210"),
        ("23BCS002", "Priya Sharma", "III B.Sc. CS - A", "priya@example.com", "9876543211"),
        ("23BCS003", "Vishnu D", "III B.Sc. CS - A", "umavishnu005@gmail.com", "9787471190"),
        ("23BCS004", "Meena Lakshmi", "III B.Sc. CS - A", "meena@example.com", "9876543213"),
        ("23BCS005", "Karthik Raja", "III B.Sc. CS - A", "karthik@example.com", "9876543214"),
    ]
    conn.executemany(
        "INSERT INTO students(register_no,name,class_name,email,phone) VALUES(?,?,?,?,?)",
        students,
    )
    marks = {
        1: [78, 82, 75, 88, 71],
        2: [95, 92, 97, 94, 90],
        3: [88, 85, 90, 92, 84],
        4: [62, 58, 65, 70, 55],
        5: [45, 38, 52, 60, 41],  # one subject below pass mark
    }
    for sid, scores in marks.items():
        for sub_id, score in enumerate(scores, start=1):
            conn.execute(
                "INSERT INTO marks(student_id,subject_id,marks_obtained) VALUES(?,?,?)",
                (sid, sub_id, score),
            )


# ---------------------------------------------------------------- helpers
def grade(pct):
    if pct >= 90:
        return "O"
    if pct >= 80:
        return "A+"
    if pct >= 70:
        return "A"
    if pct >= 60:
        return "B+"
    if pct >= 50:
        return "B"
    if pct >= PASS_MARK:
        return "C"
    return "F"


def student_result(conn, student_id):
    rows = conn.execute(
        """SELECT s.code, s.name AS subject, s.max_marks, m.marks_obtained
           FROM marks m JOIN subjects s ON s.id = m.subject_id
           WHERE m.student_id = ? ORDER BY s.code""",
        (student_id,),
    ).fetchall()
    total = sum(r["marks_obtained"] for r in rows)
    max_total = sum(r["max_marks"] for r in rows)
    pct = round(total / max_total * 100, 2) if max_total else 0
    passed = bool(rows) and all(
        r["marks_obtained"] >= PASS_MARK / 100 * r["max_marks"] for r in rows
    )
    return {
        "rows": rows,
        "total": total,
        "max_total": max_total,
        "percentage": pct,
        "grade": grade(pct) if passed else "F",
        "status": "PASS" if passed else "FAIL",
    }


def esc(v):
    return html.escape(str(v if v is not None else ""))


def layout(title, body, user=None):
    nav = ""
    if user:
        nav = """<nav>
          <a href="/dashboard">Dashboard</a><a href="/students">Students</a>
          <a href="/subjects">Subjects</a><a href="/marks">Marks Entry</a>
          <a href="/results">Results</a><a href="/analysis">Analysis</a>
          <a href="/logout">Logout</a></nav>"""
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | Student Result Management System</title>
<link rel="stylesheet" href="/static/style.css"></head><body>
<header><h1>🎓 Student Result Management System</h1>
<p>Sri Krishna Arts and Science College (SKASC)</p>{nav}</header>
<main>{body}</main>
<footer>Developed by Vishnu D. · B.Sc. Computer Science</footer>
<script src="/static/script.js"></script></body></html>"""


# ---------------------------------------------------------------- handler
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    # -- plumbing
    def send_html(self, body, status=200, extra=None):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, path, extra=None):
        self.send_response(303)
        self.send_header("Location", path)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()

    def form(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode()
        return {k: v[0] for k, v in urllib.parse.parse_qs(raw).items()}

    def current_user(self):
        c = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        token = c["session"].value if "session" in c else None
        return SESSIONS.get(token)

    def require_login(self):
        user = self.current_user()
        if not user:
            self.redirect("/login")
        return user

    # -- routes
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path, qs = parsed.path, urllib.parse.parse_qs(parsed.query)
        if path.startswith("/static/"):
            return self.serve_static(path)
        if path == "/":
            return self.redirect("/dashboard" if self.current_user() else "/login")
        if path == "/login":
            return self.login_page()
        if path == "/logout":
            return self.logout()
        if path == "/result":  # public result search by register number
            return self.public_result(qs)
        user = self.require_login()
        if not user:
            return
        routes = {
            "/dashboard": self.dashboard,
            "/students": lambda: self.students_page(qs),
            "/students/new": lambda: self.student_form(),
            "/students/edit": lambda: self.student_form(qs),
            "/subjects": self.subjects_page,
            "/marks": lambda: self.marks_page(qs),
            "/results": self.results_page,
            "/analysis": self.analysis_page,
            "/marksheet": lambda: self.marksheet(qs),
        }
        if path in routes:
            return routes[path]()
        self.send_html(layout("Not Found", "<h2>404 — Page not found</h2>"), 404)

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/login":
            return self.login_submit()
        user = self.require_login()
        if not user:
            return
        f = self.form()
        conn = db()
        try:
            if path == "/students/save":
                self.save_student(conn, f)
            elif path == "/students/delete":
                conn.execute("DELETE FROM students WHERE id=?", (f["id"],))
                conn.commit(); self.redirect("/students")
            elif path == "/subjects/save":
                conn.execute(
                    "INSERT OR REPLACE INTO subjects(code,name,max_marks) VALUES(?,?,?)",
                    (f["code"].strip().upper(), f["name"].strip(), int(f.get("max_marks") or 100)),
                )
                conn.commit(); self.redirect("/subjects")
            elif path == "/subjects/delete":
                conn.execute("DELETE FROM subjects WHERE id=?", (f["id"],))
                conn.commit(); self.redirect("/subjects")
            elif path == "/marks/save":
                self.save_marks(conn, f)
            else:
                self.send_html(layout("Not Found", "<h2>404</h2>"), 404)
        except (ValueError, sqlite3.IntegrityError) as e:
            self.send_html(layout("Error", f'<p class="error">⚠️ {esc(e)}</p>'
                                           '<p><a href="javascript:history.back()">← Go back</a></p>', user), 400)
        finally:
            conn.close()

    def serve_static(self, path):
        name = os.path.basename(path)
        full = os.path.join(BASE, "static", name)
        if not os.path.isfile(full):
            return self.send_html("Not found", 404)
        ctype = "text/css" if name.endswith(".css") else "application/javascript"
        data = open(full, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # -- auth
    def login_page(self, error=""):
        body = f"""<section class="card narrow"><h2>Admin Login</h2>
        {f'<p class="error">{esc(error)}</p>' if error else ''}
        <form method="post" action="/login">
          <label>Username<input name="username" required></label>
          <label>Password<input type="password" name="password" required></label>
          <button>Login</button></form>
        <p class="hint">Demo: <b>admin</b> / <b>admin123</b></p>
        <hr><h3>Student? Check your result</h3>
        <form method="get" action="/result">
          <label>Register Number<input name="register_no" placeholder="e.g. 23BCS003" required></label>
          <button class="secondary">View Result</button></form></section>"""
        self.send_html(layout("Login", body))

    def login_submit(self):
        f = self.form()
        ok = (f.get("username") == ADMIN_USER and
              hashlib.sha256(f.get("password", "").encode()).hexdigest() == ADMIN_PASS_HASH)
        if not ok:
            return self.login_page("Invalid username or password")
        token = secrets.token_hex(16)
        SESSIONS[token] = f["username"]
        self.redirect("/dashboard", {"Set-Cookie": f"session={token}; Path=/; HttpOnly"})

    def logout(self):
        c = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        if "session" in c:
            SESSIONS.pop(c["session"].value, None)
        self.redirect("/login", {"Set-Cookie": "session=; Path=/; Max-Age=0"})

    # -- pages
    def dashboard(self):
        conn = db()
        n_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        n_subjects = conn.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]
        results = [student_result(conn, r[0]) for r in conn.execute("SELECT id FROM students")]
        conn.close()
        passed = sum(1 for r in results if r["status"] == "PASS")
        pass_pct = round(passed / len(results) * 100, 1) if results else 0
        avg = round(sum(r["percentage"] for r in results) / len(results), 2) if results else 0
        body = f"""<h2>Dashboard</h2><div class="stats">
          <div class="stat"><span>{n_students}</span>Total Students</div>
          <div class="stat"><span>{n_subjects}</span>Subjects</div>
          <div class="stat"><span>{avg}%</span>Class Average</div>
          <div class="stat"><span>{pass_pct}%</span>Pass Percentage</div></div>
          <p><a class="btn" href="/students/new">➕ Register Student</a>
             <a class="btn" href="/marks">✏️ Enter Marks</a>
             <a class="btn" href="/analysis">📊 View Analysis</a></p>"""
        self.send_html(layout("Dashboard", body, self.current_user()))

    def students_page(self, qs):
        q = (qs.get("q", [""])[0]).strip()
        conn = db()
        rows = conn.execute(
            "SELECT * FROM students WHERE register_no LIKE ? OR name LIKE ? ORDER BY register_no",
            (f"%{q}%", f"%{q}%")).fetchall()
        conn.close()
        trs = "".join(
            f"""<tr><td>{esc(r['register_no'])}</td><td>{esc(r['name'])}</td>
            <td>{esc(r['class_name'])}</td><td>{esc(r['email'])}</td><td>{esc(r['phone'])}</td>
            <td><a href="/students/edit?id={r['id']}">Edit</a> ·
                <a href="/marks?student_id={r['id']}">Marks</a> ·
                <a href="/marksheet?id={r['id']}">Marksheet</a>
                <form method="post" action="/students/delete" class="inline"
                      onsubmit="return confirm('Delete this student?')">
                  <input type="hidden" name="id" value="{r['id']}">
                  <button class="link danger">Delete</button></form></td></tr>"""
            for r in rows) or '<tr><td colspan="6">No students found.</td></tr>'
        body = f"""<h2>Students</h2>
        <form method="get" class="search"><input name="q" value="{esc(q)}"
          placeholder="Search by register no / name"><button>Search</button>
          <a class="btn" href="/students/new">➕ New Student</a></form>
        <table><tr><th>Register No</th><th>Name</th><th>Class</th><th>Email</th>
        <th>Phone</th><th>Actions</th></tr>{trs}</table>"""
        self.send_html(layout("Students", body, self.current_user()))

    def student_form(self, qs=None):
        s = None
        if qs and qs.get("id"):
            conn = db()
            s = conn.execute("SELECT * FROM students WHERE id=?", (qs["id"][0],)).fetchone()
            conn.close()
        v = lambda k: esc(s[k]) if s else ""
        body = f"""<section class="card"><h2>{'Edit' if s else 'Register'} Student</h2>
        <form method="post" action="/students/save">
          <input type="hidden" name="id" value="{v('id')}">
          <label>Register Number<input name="register_no" value="{v('register_no')}" required></label>
          <label>Full Name<input name="name" value="{v('name')}" required></label>
          <label>Class<input name="class_name" value="{v('class_name') or 'III B.Sc. CS - A'}" required></label>
          <label>Email<input type="email" name="email" value="{v('email')}"></label>
          <label>Phone<input name="phone" value="{v('phone')}" pattern="[0-9]{{10}}" title="10-digit mobile number"></label>
          <button>Save Student</button></form></section>"""
        self.send_html(layout("Student", body, self.current_user()))

    def save_student(self, conn, f):
        reg, name = f["register_no"].strip().upper(), f["name"].strip()
        if not reg or not name:
            raise ValueError("Register number and name are required")
        if f.get("id"):
            conn.execute(
                "UPDATE students SET register_no=?,name=?,class_name=?,email=?,phone=? WHERE id=?",
                (reg, name, f["class_name"], f.get("email"), f.get("phone"), f["id"]))
        else:
            conn.execute(
                "INSERT INTO students(register_no,name,class_name,email,phone) VALUES(?,?,?,?,?)",
                (reg, name, f["class_name"], f.get("email"), f.get("phone")))
        conn.commit()
        self.redirect("/students")

    def subjects_page(self):
        conn = db()
        rows = conn.execute("SELECT * FROM subjects ORDER BY code").fetchall()
        conn.close()
        trs = "".join(
            f"""<tr><td>{esc(r['code'])}</td><td>{esc(r['name'])}</td><td>{r['max_marks']}</td>
            <td><form method="post" action="/subjects/delete" class="inline"
                  onsubmit="return confirm('Delete this subject and its marks?')">
                  <input type="hidden" name="id" value="{r['id']}">
                  <button class="link danger">Delete</button></form></td></tr>"""
            for r in rows)
        body = f"""<h2>Subjects</h2>
        <table><tr><th>Code</th><th>Subject</th><th>Max Marks</th><th>Actions</th></tr>{trs}</table>
        <section class="card"><h3>Add Subject</h3>
        <form method="post" action="/subjects/save">
          <label>Code<input name="code" placeholder="CS106" required></label>
          <label>Name<input name="name" required></label>
          <label>Max Marks<input type="number" name="max_marks" value="100" min="1"></label>
          <button>Add Subject</button></form></section>"""
        self.send_html(layout("Subjects", body, self.current_user()))

    def marks_page(self, qs):
        conn = db()
        students = conn.execute("SELECT * FROM students ORDER BY register_no").fetchall()
        subjects = conn.execute("SELECT * FROM subjects ORDER BY code").fetchall()
        sid = qs.get("student_id", [str(students[0]["id"]) if students else ""])[0]
        existing = {}
        if sid:
            existing = {r["subject_id"]: r["marks_obtained"] for r in conn.execute(
                "SELECT * FROM marks WHERE student_id=?", (sid,))}
        conn.close()
        options = "".join(
            f'<option value="{s["id"]}"{" selected" if str(s["id"]) == sid else ""}>'
            f'{esc(s["register_no"])} — {esc(s["name"])}</option>' for s in students)
        fields = "".join(
            f"""<label>{esc(sub['code'])} · {esc(sub['name'])} (max {sub['max_marks']})
                <input type="number" step="0.5" min="0" max="{sub['max_marks']}"
                       name="marks_{sub['id']}" value="{existing.get(sub['id'], '')}"></label>"""
            for sub in subjects)
        body = f"""<h2>Marks Entry</h2>
        <form method="get"><label>Select Student
          <select name="student_id" onchange="this.form.submit()">{options}</select></label></form>
        <section class="card"><form method="post" action="/marks/save">
          <input type="hidden" name="student_id" value="{esc(sid)}">{fields}
          <button>Save Marks</button></form></section>"""
        self.send_html(layout("Marks Entry", body, self.current_user()))

    def save_marks(self, conn, f):
        sid = int(f["student_id"])
        subjects = conn.execute("SELECT * FROM subjects").fetchall()
        for sub in subjects:
            raw = f.get(f"marks_{sub['id']}", "").strip()
            if raw == "":
                continue
            val = float(raw)
            if not 0 <= val <= sub["max_marks"]:
                raise ValueError(f"{sub['code']}: marks must be between 0 and {sub['max_marks']}")
            conn.execute(
                """INSERT INTO marks(student_id,subject_id,marks_obtained) VALUES(?,?,?)
                   ON CONFLICT(student_id,subject_id) DO UPDATE SET marks_obtained=excluded.marks_obtained""",
                (sid, sub["id"], val))
        conn.commit()
        self.redirect(f"/marksheet?id={sid}")

    def results_page(self):
        conn = db()
        students = conn.execute("SELECT * FROM students ORDER BY register_no").fetchall()
        trs = ""
        for s in students:
            r = student_result(conn, s["id"])
            trs += f"""<tr><td>{esc(s['register_no'])}</td><td>{esc(s['name'])}</td>
              <td>{r['total']:g}/{r['max_total']}</td><td>{r['percentage']}%</td>
              <td>{r['grade']}</td><td class="{r['status'].lower()}">{r['status']}</td>
              <td><a href="/marksheet?id={s['id']}">Marksheet</a></td></tr>"""
        conn.close()
        body = f"""<h2>Results</h2><table><tr><th>Register No</th><th>Name</th><th>Total</th>
        <th>Percentage</th><th>Grade</th><th>Status</th><th></th></tr>{trs}</table>"""
        self.send_html(layout("Results", body, self.current_user()))

    def marksheet_html(self, conn, student):
        r = student_result(conn, student["id"])
        rows = "".join(
            f"""<tr><td>{esc(x['code'])}</td><td>{esc(x['subject'])}</td>
            <td>{x['max_marks']}</td><td>{x['marks_obtained']:g}</td>
            <td>{grade(x['marks_obtained'] / x['max_marks'] * 100)}</td></tr>"""
            for x in r["rows"]) or '<tr><td colspan="5">No marks entered yet.</td></tr>'
        return f"""<section class="card marksheet">
          <h2>Sri Krishna Arts and Science College</h2><h3>Statement of Marks</h3>
          <p><b>Name:</b> {esc(student['name'])} &nbsp; <b>Register No:</b> {esc(student['register_no'])}
             &nbsp; <b>Class:</b> {esc(student['class_name'])}</p>
          <table><tr><th>Code</th><th>Subject</th><th>Max</th><th>Obtained</th><th>Grade</th></tr>{rows}
          <tr class="total"><td colspan="2">Total</td><td>{r['max_total']}</td>
          <td>{r['total']:g}</td><td>{r['grade']}</td></tr></table>
          <p><b>Percentage:</b> {r['percentage']}% &nbsp;
             <b>Result:</b> <span class="{r['status'].lower()}">{r['status']}</span></p>
          <button class="no-print" onclick="window.print()">🖨️ Print Marksheet</button></section>"""

    def marksheet(self, qs):
        conn = db()
        s = conn.execute("SELECT * FROM students WHERE id=?", (qs.get("id", [""])[0],)).fetchone()
        body = self.marksheet_html(conn, s) if s else "<h2>Student not found</h2>"
        conn.close()
        self.send_html(layout("Marksheet", body, self.current_user()))

    def public_result(self, qs):
        reg = qs.get("register_no", [""])[0].strip().upper()
        conn = db()
        s = conn.execute("SELECT * FROM students WHERE register_no=?", (reg,)).fetchone()
        body = (self.marksheet_html(conn, s) if s else
                f'<p class="error">No result found for register number {esc(reg)}.</p>')
        conn.close()
        self.send_html(layout("Result", body + '<p class="no-print"><a href="/login">← Back</a></p>'))

    def analysis_page(self):
        conn = db()
        students = conn.execute("SELECT * FROM students").fetchall()
        data = [(s, student_result(conn, s["id"])) for s in students]
        subject_avg = conn.execute(
            """SELECT s.code, s.name, ROUND(AVG(m.marks_obtained),1) AS avg_mark,
                      MAX(m.marks_obtained) AS top_mark
               FROM subjects s LEFT JOIN marks m ON m.subject_id = s.id
               GROUP BY s.id ORDER BY s.code""").fetchall()
        conn.close()
        data.sort(key=lambda x: x[1]["percentage"], reverse=True)
        topper = data[0] if data else None
        passed = sum(1 for _, r in data if r["status"] == "PASS")
        avg = round(sum(r["percentage"] for _, r in data) / len(data), 2) if data else 0
        rank_rows = "".join(
            f"<tr><td>{i}</td><td>{esc(s['register_no'])}</td><td>{esc(s['name'])}</td>"
            f"<td>{r['percentage']}%</td><td>{r['grade']}</td>"
            f"<td class=\"{r['status'].lower()}\">{r['status']}</td></tr>"
            for i, (s, r) in enumerate(data, 1))
        sub_rows = "".join(
            f"<tr><td>{esc(x['code'])}</td><td>{esc(x['name'])}</td>"
            f"<td>{x['avg_mark'] if x['avg_mark'] is not None else '-'}</td>"
            f"<td>{x['top_mark']:g}</td></tr>" if x["top_mark"] is not None else
            f"<tr><td>{esc(x['code'])}</td><td>{esc(x['name'])}</td><td>-</td><td>-</td></tr>"
            for x in subject_avg)
        body = f"""<h2>Performance Analysis</h2><div class="stats">
          <div class="stat"><span>{avg}%</span>Class Average</div>
          <div class="stat"><span>{passed}/{len(data)}</span>Students Passed</div>
          <div class="stat"><span>{round(passed/len(data)*100,1) if data else 0}%</span>Pass Percentage</div>
          <div class="stat"><span>{esc(topper[0]['name']) if topper else '-'}</span>
            Class Topper ({topper[1]['percentage'] if topper else 0}%)</div></div>
          <h3>Rank List</h3><table><tr><th>Rank</th><th>Register No</th><th>Name</th>
          <th>Percentage</th><th>Grade</th><th>Status</th></tr>{rank_rows}</table>
          <h3>Subject-wise Performance</h3><table><tr><th>Code</th><th>Subject</th>
          <th>Class Average</th><th>Highest Mark</th></tr>{sub_rows}</table>"""
        self.send_html(layout("Analysis", body, self.current_user()))


if __name__ == "__main__":
    init_db()
    print(f"Student Result Management System running at http://localhost:{PORT}")
    print("Demo admin login: admin / admin123")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
