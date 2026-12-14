"""
Library Management System - schema + dummy data (SQLite)
Run:  python library_db.py
Creates: library.db in the same folder (recreated on every run).
No extra packages needed; sqlite3 ships with Python.
"""
import os
import sqlite3
import hashlib

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db")


def hp(pw: str) -> str:
    """Hash dummy passwords (never store plain text, even for demos)."""
    return hashlib.sha256(pw.encode()).hexdigest()


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE User (
    user_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    email     TEXT NOT NULL UNIQUE,
    password  TEXT NOT NULL,
    role      TEXT NOT NULL CHECK (role IN ('admin','librarian','member'))
);

CREATE TABLE Member (
    member_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL UNIQUE,
    phone     TEXT,
    address   TEXT,
    join_date TEXT NOT NULL,
    status    TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','inactive','suspended')),
    FOREIGN KEY (user_id) REFERENCES User(user_id)
);

CREATE TABLE Category (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE Book (
    book_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title            TEXT NOT NULL,
    author           TEXT NOT NULL,
    isbn             TEXT NOT NULL UNIQUE,
    category_id      INTEGER NOT NULL,
    total_copies     INTEGER NOT NULL CHECK (total_copies >= 0),
    available_copies INTEGER NOT NULL CHECK (available_copies >= 0),
    FOREIGN KEY (category_id) REFERENCES Category(category_id)
);

CREATE TABLE IssueRecord (
    issue_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id     INTEGER NOT NULL,
    member_id   INTEGER NOT NULL,
    issue_date  TEXT NOT NULL,
    due_date    TEXT NOT NULL,
    return_date TEXT,
    FOREIGN KEY (book_id)   REFERENCES Book(book_id),
    FOREIGN KEY (member_id) REFERENCES Member(member_id)
);

CREATE TABLE Reservation (
    reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id        INTEGER NOT NULL,
    member_id      INTEGER NOT NULL,
    reserved_at    TEXT NOT NULL,
    status         TEXT NOT NULL CHECK (status IN ('pending','fulfilled','cancelled')),
    FOREIGN KEY (book_id)   REFERENCES Book(book_id),
    FOREIGN KEY (member_id) REFERENCES Member(member_id)
);

CREATE TABLE Fine (
    fine_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_id INTEGER NOT NULL,
    amount   REAL NOT NULL CHECK (amount >= 0),
    status   TEXT NOT NULL CHECK (status IN ('unpaid','paid')),
    paid_at  TEXT,
    FOREIGN KEY (issue_id) REFERENCES IssueRecord(issue_id)
);

CREATE TABLE Recommendation (
    rec_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id    INTEGER NOT NULL,
    book_id      INTEGER NOT NULL,
    score        REAL NOT NULL CHECK (score BETWEEN 0 AND 1),
    generated_at TEXT NOT NULL,
    FOREIGN KEY (member_id) REFERENCES Member(member_id),
    FOREIGN KEY (book_id)   REFERENCES Book(book_id)
);
"""

# ---------------------------------------------------------------- dummy data
USERS = [  # name, email, password, role
    ("Admin Anita",     "admin@library.com",   hp("admin123"),  "admin"),
    ("Librarian Rahul", "rahul@library.com",   hp("lib123"),    "librarian"),
    ("Priya Sharma",    "priya@example.com",   hp("pass123"),   "member"),
    ("Amit Patil",      "amit@example.com",    hp("pass123"),   "member"),
    ("Sneha Kulkarni",  "sneha@example.com",   hp("pass123"),   "member"),
    ("Rohan Deshmukh",  "rohan@example.com",   hp("pass123"),   "member"),
    ("Neha Joshi",      "neha@example.com",    hp("pass123"),   "member"),
    ("Vikram Singh",    "vikram@example.com",  hp("pass123"),   "member"),
]

MEMBERS = [  # user_id, phone, address, join_date, status
    (3, "9876500001", "Kothrud, Pune",       "2026-01-10", "active"),
    (4, "9876500002", "Baner, Pune",         "2026-02-15", "active"),
    (5, "9876500003", "Hadapsar, Pune",      "2026-03-05", "active"),
    (6, "9876500004", "Viman Nagar, Pune",   "2026-04-20", "active"),
    (7, "9876500005", "Wakad, Pune",         "2026-06-01", "active"),
    (8, "9876500006", "Shivajinagar, Pune",  "2026-07-12", "suspended"),
]

CATEGORIES = [
    ("Technology", "Programming, software engineering and IT"),
    ("History",    "World and regional history"),
    ("Science",    "Physics, biology and general science"),
    ("Fiction",    "Novels and short stories"),
    ("Self-Help",  "Personal development and productivity"),
]

BOOKS = [  # title, author, isbn, category_id, total, available
    ("Clean Code",                "Robert C. Martin",     "9780132350884", 1, 5, 5),
    ("The Pragmatic Programmer",  "Andrew Hunt",          "9780135957059", 1, 4, 4),
    ("Sapiens",                   "Yuval Noah Harari",    "9780062316097", 2, 3, 2),
    ("A Brief History of Time",   "Stephen Hawking",      "9780553380163", 3, 3, 3),
    ("The Selfish Gene",          "Richard Dawkins",      "9780198788607", 3, 2, 0),
    ("1984",                      "George Orwell",        "9780451524935", 4, 6, 5),
    ("To Kill a Mockingbird",     "Harper Lee",           "9780061120084", 4, 4, 4),
    ("Atomic Habits",             "James Clear",          "9780735211292", 5, 5, 4),
    ("The Alchemist",             "Paulo Coelho",         "9780062315007", 4, 4, 4),
    ("Python Crash Course",       "Eric Matthes",         "9781593279288", 1, 3, 2),
]

ISSUES = [  # book_id, member_id, issue_date, due_date, return_date
    (1, 1, "2026-11-01", "2026-11-15", "2026-11-14"),
    (2, 2, "2026-11-05", "2026-11-19", "2026-11-27"),   # returned late
    (3, 3, "2026-11-20", "2026-12-04", None),           # overdue
    (6, 4, "2026-12-01", "2026-12-15", None),
    (8, 5, "2026-12-05", "2026-12-19", None),
    (4, 1, "2026-10-10", "2026-10-24", "2026-11-03"),   # returned late
    (10, 2, "2026-12-08", "2026-12-22", None),
    (5, 6, "2026-11-10", "2026-11-24", None),           # overdue
    (5, 3, "2026-11-12", "2026-11-26", None),           # overdue
]

RESERVATIONS = [  # book_id, member_id, reserved_at, status
    (5, 4, "2026-12-02 10:15:00", "pending"),
    (5, 5, "2026-12-03 14:30:00", "pending"),
    (1, 6, "2026-10-28 09:00:00", "fulfilled"),
    (3, 2, "2026-11-18 16:45:00", "cancelled"),
]

FINES = [  # issue_id, amount, status, paid_at   (Rs 5 per late day)
    (2, 40.0,  "paid",   "2026-11-27 12:00:00"),
    (6, 50.0,  "paid",   "2026-11-03 11:20:00"),
    (3, 50.0,  "unpaid", None),
    (8, 100.0, "unpaid", None),
]

RECOMMENDATIONS = [  # member_id, book_id, score, generated_at
    (1, 2,  0.92, "2026-12-10 08:00:00"),
    (1, 10, 0.88, "2026-12-10 08:00:00"),
    (2, 1,  0.85, "2026-12-10 08:00:00"),
    (3, 9,  0.77, "2026-12-10 08:00:00"),
    (4, 7,  0.81, "2026-12-10 08:00:00"),
    (5, 8,  0.90, "2026-12-10 08:00:00"),
    (5, 6,  0.69, "2026-12-10 08:00:00"),
    (6, 4,  0.73, "2026-12-10 08:00:00"),
]


def build_database() -> sqlite3.Connection:
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
    con = sqlite3.connect(DB_FILE)
    con.executescript(SCHEMA)
    cur = con.cursor()

    cur.executemany("INSERT INTO User (name,email,password,role) VALUES (?,?,?,?)", USERS)
    cur.executemany("INSERT INTO Member (user_id,phone,address,join_date,status) VALUES (?,?,?,?,?)", MEMBERS)
    cur.executemany("INSERT INTO Category (name,description) VALUES (?,?)", CATEGORIES)
    cur.executemany(
        "INSERT INTO Book (title,author,isbn,category_id,total_copies,available_copies) VALUES (?,?,?,?,?,?)",
        BOOKS)
    cur.executemany(
        "INSERT INTO IssueRecord (book_id,member_id,issue_date,due_date,return_date) VALUES (?,?,?,?,?)",
        ISSUES)
    cur.executemany(
        "INSERT INTO Reservation (book_id,member_id,reserved_at,status) VALUES (?,?,?,?)",
        RESERVATIONS)
    cur.executemany("INSERT INTO Fine (issue_id,amount,status,paid_at) VALUES (?,?,?,?)", FINES)
    cur.executemany(
        "INSERT INTO Recommendation (member_id,book_id,score,generated_at) VALUES (?,?,?,?)",
        RECOMMENDATIONS)
    con.commit()
    return con


def show(con, title, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    print(f"\n=== {title} ({len(rows)} rows) ===")
    widths = [max(len(str(c)), *(len(str(r[i])) for r in rows)) if rows else len(c)
              for i, c in enumerate(cols)]
    print(" | ".join(c.ljust(w) for c, w in zip(cols, widths)))
    print("-+-".join("-" * w for w in widths))
    for r in rows:
        print(" | ".join(str(v).ljust(w) for v, w in zip(r, widths)))


if __name__ == "__main__":
    con = build_database()
    print(f"Database created: {DB_FILE}")

    # Quick look at every table
    for t in ["User", "Member", "Category", "Book", "IssueRecord",
              "Reservation", "Fine", "Recommendation"]:
        show(con, t, f"SELECT * FROM {t}")

    # Sample queries
    show(con, "Currently issued books", """
        SELECT i.issue_id, b.title, u.name AS member, i.issue_date, i.due_date
        FROM IssueRecord i
        JOIN Book b   ON b.book_id = i.book_id
        JOIN Member m ON m.member_id = i.member_id
        JOIN User u   ON u.user_id = m.user_id
        WHERE i.return_date IS NULL""")

    show(con, "Overdue books (as of 2026-12-14)", """
        SELECT b.title, u.name AS member, i.due_date,
               CAST(julianday('2026-12-14') - julianday(i.due_date) AS INTEGER) AS days_late
        FROM IssueRecord i
        JOIN Book b   ON b.book_id = i.book_id
        JOIN Member m ON m.member_id = i.member_id
        JOIN User u   ON u.user_id = m.user_id
        WHERE i.return_date IS NULL AND i.due_date < '2026-12-14'""")

    show(con, "Unpaid fines per member", """
        SELECT u.name AS member, SUM(f.amount) AS total_unpaid
        FROM Fine f
        JOIN IssueRecord i ON i.issue_id = f.issue_id
        JOIN Member m ON m.member_id = i.member_id
        JOIN User u ON u.user_id = m.user_id
        WHERE f.status = 'unpaid'
        GROUP BY u.name""")

    show(con, "Top recommendations", """
        SELECT u.name AS member, b.title, r.score
        FROM Recommendation r
        JOIN Member m ON m.member_id = r.member_id
        JOIN User u ON u.user_id = m.user_id
        JOIN Book b ON b.book_id = r.book_id
        ORDER BY r.score DESC LIMIT 5""")

    con.close()