import os
import sqlite3
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g
)
from flask_session import Session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_USE_SIGNER"] = True
app.config["SESSION_FILE_DIR"] = "./flask_session/"
Session(app)

DATABASE = "notes.db"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        with open("schema.sql", "r", encoding="utf-8") as f:
            db.executescript(f.read())
        db.commit()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Пожалуйста, войдите в систему", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function



@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if not username or not password:
            flash("Заполните все поля", "danger")
            return redirect(url_for("register"))

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )
            db.commit()
            flash("Регистрация успешна! Войдите.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Пользователь с таким именем уже существует", "danger")
            return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Вы вошли в систему", "success")
            return redirect(url_for("index"))
        else:
            flash("Неверное имя пользователя или пароль", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("login"))



@app.route("/")
@login_required
def index():
    db = get_db()
    notes = db.execute(
        """
        SELECT notes.*, categories.name AS category_name
        FROM notes
        LEFT JOIN categories ON notes.category_id = categories.id
        WHERE notes.user_id = ?
        ORDER BY notes.created_at DESC
        """,
        (session["user_id"],),
    ).fetchall()
    return render_template("index.html", notes=notes)


@app.route("/note/create", methods=["GET", "POST"])
@login_required
def create_note():
    db = get_db()
    categories = db.execute("SELECT * FROM categories").fetchall()

    if request.method == "POST":
        title = request.form["title"].strip()
        content = request.form["content"].strip()
        category_id = request.form.get("category_id") or None

        if not title:
            flash("Заголовок обязателен", "danger")
            return redirect(url_for("create_note"))

        db.execute(
            "INSERT INTO notes (user_id, category_id, title, content) VALUES (?, ?, ?, ?)",
            (session["user_id"], category_id, title, content),
        )
        db.commit()
        flash("Заметка создана", "success")
        return redirect(url_for("index"))

    return render_template("note_form.html", note=None, categories=categories)


@app.route("/note/<int:note_id>")
@login_required
def view_note(note_id):
    db = get_db()
    note = db.execute(
        """
        SELECT notes.*, categories.name AS category_name
        FROM notes
        LEFT JOIN categories ON notes.category_id = categories.id
        WHERE notes.id = ? AND notes.user_id = ?
        """,
        (note_id, session["user_id"]),
    ).fetchone()

    if note is None:
        flash("Заметка не найдена или у вас нет доступа", "danger")
        return redirect(url_for("index"))

    return render_template("note_detail.html", note=note)


@app.route("/note/<int:note_id>/edit", methods=["GET", "POST"])
@login_required
def edit_note(note_id):
    db = get_db()
    note = db.execute(
        "SELECT * FROM notes WHERE id = ? AND user_id = ?",
        (note_id, session["user_id"]),
    ).fetchone()

    if note is None:
        flash("Заметка не найдена или у вас нет доступа", "danger")
        return redirect(url_for("index"))

    categories = db.execute("SELECT * FROM categories").fetchall()

    if request.method == "POST":
        title = request.form["title"].strip()
        content = request.form["content"].strip()
        category_id = request.form.get("category_id") or None

        if not title:
            flash("Заголовок обязателен", "danger")
            return redirect(url_for("edit_note", note_id=note_id))

        db.execute(
            "UPDATE notes SET title = ?, content = ?, category_id = ? "
            "WHERE id = ? AND user_id = ?",
            (title, content, category_id, note_id, session["user_id"]),
        )
        db.commit()
        flash("Заметка обновлена", "success")
        return redirect(url_for("view_note", note_id=note_id))

    return render_template("note_form.html", note=note, categories=categories)


@app.route("/note/<int:note_id>/delete", methods=["POST"])
@login_required
def delete_note(note_id):
    db = get_db()
    note = db.execute(
        "SELECT id FROM notes WHERE id = ? AND user_id = ?",
        (note_id, session["user_id"]),
    ).fetchone()

    if note is None:
        flash("Заметка не найдена или у вас нет доступа", "danger")
        return redirect(url_for("index"))

    db.execute(
        "DELETE FROM notes WHERE id = ? AND user_id = ?",
        (note_id, session["user_id"]),
    )
    db.commit()
    flash("Заметка удалена", "success")
    return redirect(url_for("index"))



@app.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    db = get_db()
    if request.method == "POST":
        name = request.form["name"].strip()
        if not name:
            flash("Название категории обязательно", "danger")
        else:
            try:
                db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
                db.commit()
                flash("Категория добавлена", "success")
            except sqlite3.IntegrityError:
                flash("Такая категория уже существует", "danger")
        return redirect(url_for("categories"))

    cats = db.execute("SELECT * FROM categories").fetchall()
    return render_template("categories.html", categories=cats)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)