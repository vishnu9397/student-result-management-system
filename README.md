# 🎓 Student Result Management System

A web-based application designed to streamline and automate the process of
managing student academic records at **Sri Krishna Arts and Science College
(SKASC)**. It provides an intuitive, user-friendly interface for
administrators to efficiently handle **student registration, marks entry,
result generation, and performance analysis**.

> Developed by **Vishnu D.** — B.Sc. Computer Science (2023–2026),
> Sri Krishna Arts and Science College, Coimbatore.

## ✨ Features

- **Secure admin login** (demo: `admin` / `admin123`)
- **Student management (CRUD)** — register, edit, delete and search students
  by register number or name
- **Subject management** — add/remove subjects with maximum marks
- **Marks entry** — per-student subject-wise marks with range validation
  (0 – max marks) and live highlighting of marks below the pass mark (40)
- **Automatic result calculation** — total, percentage, grade
  (O / A+ / A / B+ / B / C / F) and PASS/FAIL status
- **Public result search** — students view their result using only their
  register number (no login needed)
- **Printable marksheet** — clean print layout via the browser print dialog
- **Performance analysis dashboard** — class average, pass percentage,
  class topper, full rank list, and subject-wise average/highest marks

## 🛠️ Tech Stack

| Layer    | Technology                                             |
|----------|--------------------------------------------------------|
| Frontend | HTML5, CSS3, JavaScript (responsive, print styles)     |
| Backend  | Python 3 (standard library — zero dependencies)        |
| Database | SQLite for instant local run · MySQL schema included   |

The original resume project stack is **PHP, MySQL, JavaScript, HTML, CSS**
with CRUD operations, relational database design, data validation, secure
admin login, SQL queries and server-side form handling. This implementation
mirrors that design; `database/schema.sql` contains the full MySQL schema
and seed data, and the SQL used in the app ports directly to MySQL.

## 🚀 How to Run

No installation needed — only Python 3:

```bash
cd student-result-management-system
python3 app.py
```

Then open **http://localhost:5000** and log in with:

- Username: `admin`
- Password: `admin123`

The database (`database/results.db`) is created automatically on first run
with seed data (5 students, 5 subjects, sample marks). Delete that file to
reset to the seed data. To use a different port: `PORT=8080 python3 app.py`.

**Try the public result search:** on the login page, enter register number
`23BCS003` to see a sample marksheet without logging in.

### Using MySQL instead

```bash
mysql -u root -p < database/schema.sql
```

This creates `student_result_db` with the `students`, `subjects` and
`marks` tables plus the same seed data.

## 📸 Screenshots (what each screen looks like)

- **Login** — gradient college header, admin login card, and a student
  result-search box below it.
- **Dashboard** — four stat cards: total students, subjects, class average
  and pass percentage, with quick-action buttons.
- **Students** — searchable table (register no, name, class, email, phone)
  with Edit / Marks / Marksheet / Delete actions per row.
- **Marks Entry** — student dropdown with one validated input per subject;
  marks below 40 are highlighted red as you type.
- **Results** — every student's total, percentage, grade and PASS/FAIL
  status in one table.
- **Marksheet** — formal statement of marks with subject-wise grades,
  total, percentage and a Print button (print stylesheet hides navigation).
- **Analysis** — class average, pass count/percentage, topper card, rank
  list and subject-wise performance table.

## 🗄️ Database Design

```
students (id, register_no UNIQUE, name, class_name, email, phone, created_at)
subjects (id, code UNIQUE, name, max_marks)
marks    (id, student_id FK → students, subject_id FK → subjects,
          marks_obtained, UNIQUE(student_id, subject_id))
```

- One student has many marks; one subject has many marks.
- Deleting a student or subject cascades to its marks.
- Result logic: `percentage = total / max_total × 100`; a student **passes**
  only if every subject mark is at least 40% of that subject's max marks.

## 📁 Project Structure

```
student-result-management-system/
├── app.py                  # Backend: routes, auth, CRUD, result logic
├── static/
│   ├── style.css           # Responsive UI + print marksheet styles
│   └── script.js           # Client-side validation & helpers
├── database/
│   └── schema.sql          # MySQL schema + seed data
├── README.md
└── .gitignore
```

## 🔮 Future Enhancements

- Role-based access (admin / faculty / student accounts)
- Semester-wise results and CGPA calculation
- PDF marksheet download and email result notification
- Charts for subject-wise and class-wise performance
