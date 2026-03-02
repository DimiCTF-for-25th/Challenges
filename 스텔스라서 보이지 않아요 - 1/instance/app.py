import os
import sqlite3
from flask import Flask, request, send_from_directory, make_response, abort, session

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FLAG2 = "DIMI{cookie_is_yummy}"
FLAG3 = "DIMI{oh_no!_my_account!!}"
FLAG4 = os.environ.get("FLAG4", "DIMI{I_love_xss}")
DB_PATH = os.path.join(BASE_DIR, "users.db")
SERVER_BOOT_ID = os.urandom(16).hex()

app = Flask(__name__, static_folder=".", static_url_path="")
app.secret_key = os.environ.get("APP_SECRET_KEY", os.urandom(32).hex())


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            userid TEXT UNIQUE,
            userpassword TEXT
        )
        """
    )
    cur.execute("SELECT COUNT(*) FROM users")
    cnt = cur.fetchone()[0]
    if cnt == 0:
        cur.executemany(
            "INSERT INTO users (userid, userpassword) VALUES (?, ?)",
            [
                ("MoFW", "this_is_not_the_pw"),
                ("user", "pass"),
            ],
        )
    conn.commit()
    conn.close()


def query_db(query):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(query).fetchall()
        return rows
    finally:
        conn.close()


def render_index_or_page(path="index.html"):
    if path == "index.html":
        response = make_response(send_from_directory(BASE_DIR, "index.html"))
        response.set_cookie("FLAG2", FLAG2, samesite="Lax", path="/")
        return response
    if path in {"index.html", "login.html", "member.html", "award.html", "README.md", "_headers"}:
        return send_from_directory(BASE_DIR, path)

    if path.startswith("css/") or path.startswith("js/") or path.startswith("images/"):
        target = os.path.join(BASE_DIR, path)
        if os.path.exists(target) and not os.path.isdir(target):
            return send_from_directory(BASE_DIR, path)

    abort(404)


def is_logged_in_admin():
    if session.get("is_admin") is not True:
        return False
    if session.get("userid") != "MoFW":
        return False
    return session.get("boot") == SERVER_BOOT_ID


@app.route("/")
def home():
    return render_index_or_page("index.html")


@app.route("/index.html")
def index_html():
    return render_index_or_page("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_index_or_page("login.html")

    userid = request.form.get("userid", "")
    userpassword = request.form.get("userpassword", "")

    # intentionally vulnerable SQL construction (CTF challenge)
    q = f"select * from users where userid='{userid}' and userpassword='{userpassword}'"

    try:
        rows = query_db(q)
    except Exception as e:
        msg = str(e).replace("\\", "\\\\").replace('"', '\\"')
        return f'<script>alert("DB ERROR: {msg}");history.go(-1);</script>'

    if rows:
        found_user = rows[0]["userid"]
        if found_user == "MoFW":
            session["is_admin"] = True
            session["userid"] = found_user
            session["boot"] = SERVER_BOOT_ID
        return f'<script>sessionStorage.removeItem("FLAG3"); sessionStorage.setItem("isAdmin","1"); sessionStorage.setItem("FLAG4","{FLAG4}"); alert("FLAG3={FLAG3}"); location.href="/member.html";</script>'
        return f'<script>alert("hello {found_user}");history.go(-1);</script>'

    return '<script>alert("wrong");history.go(-1);</script>'


@app.route("/member.flag")
def member_flag():
    return f"FLAG4={FLAG4}", 200, {"Content-Type": "text/plain"}


@app.route("/member.html")
def member_html():
    if not is_logged_in_admin():
        session.clear()
        abort(403)
    return render_index_or_page("member.html")


@app.route("/<path:path>", methods=["GET"])
def static_files(path):
    return render_index_or_page(path)


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "31337")))
