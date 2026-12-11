import os
import sqlite3
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g, current_app
)
from flask_session import Session
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with open(current_app.config["SCHEMA_FILE"], "r", encoding="utf-8") as f:
        db.executescript(f.read())
    db.commit()


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Пожалуйста, войдите в систему", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def parse_int(value):
    """Пустая строка или мусор"""
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def parse_float(value):
    """Пустая строка или мусор"""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def validate_year(year):
    return year is None or 1888 <= year <= 2100


def validate_rating(rating):
    return rating is None or 0 <= rating <= 10




def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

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


def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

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

        flash("Неверное имя пользователя или пароль", "danger")

    return render_template("login.html")


def logout():
    session.clear()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("login"))


@login_required
def index():
    db = get_db()
    movies = db.execute(
        """
        SELECT movies.*, directors.name AS director_name
        FROM movies
        LEFT JOIN directors ON movies.director_id = directors.id
        WHERE movies.user_id = ?
        ORDER BY movies.created_at DESC
        """,
        (session["user_id"],),
    ).fetchall()
    return render_template("index.html", movies=movies)


@login_required
def create_movie():
    db = get_db()
    directors = db.execute(
        "SELECT * FROM directors WHERE user_id = ? ORDER BY name",
        (session["user_id"],),
    ).fetchall()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        year = parse_int(request.form.get("year"))
        genre = request.form.get("genre", "").strip()
        rating = parse_float(request.form.get("rating"))
        director_id = request.form.get("director_id") or None

        if not title:
            flash("Название фильма обязательно", "danger")
            return redirect(url_for("create_movie"))

        if not validate_year(year):
            flash("Год должен быть между 1888 и 2100", "danger")
            return redirect(url_for("create_movie"))

        if not validate_rating(rating):
            flash("Рейтинг должен быть от 0 до 10", "danger")
            return redirect(url_for("create_movie"))

        if director_id:
            ok = db.execute(
                "SELECT id FROM directors WHERE id = ? AND user_id = ?",
                (director_id, session["user_id"]),
            ).fetchone()
            if not ok:
                flash("Режиссёр не найден", "danger")
                return redirect(url_for("create_movie"))

        db.execute(
            "INSERT INTO movies (user_id, director_id, title, year, genre, rating) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (session["user_id"], director_id, title, year, genre, rating),
        )
        db.commit()
        flash("Фильм добавлен", "success")
        return redirect(url_for("index"))

    return render_template("movie_form.html", movie=None, directors=directors)


@login_required
def view_movie(movie_id):
    db = get_db()
    movie = db.execute(
        """
        SELECT movies.*, directors.name AS director_name,
               directors.country AS director_country
        FROM movies
        LEFT JOIN directors ON movies.director_id = directors.id
        WHERE movies.id = ? AND movies.user_id = ?
        """,
        (movie_id, session["user_id"]),
    ).fetchone()

    if movie is None:
        flash("Фильм не найден или у вас нет доступа", "danger")
        return redirect(url_for("index"))

    return render_template("movie_detail.html", movie=movie)


@login_required
def edit_movie(movie_id):
    db = get_db()
    movie = db.execute(
        "SELECT * FROM movies WHERE id = ? AND user_id = ?",
        (movie_id, session["user_id"]),
    ).fetchone()

    if movie is None:
        flash("Фильм не найден или у вас нет доступа", "danger")
        return redirect(url_for("index"))

    directors = db.execute(
        "SELECT * FROM directors WHERE user_id = ? ORDER BY name",
        (session["user_id"],),
    ).fetchall()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        year = parse_int(request.form.get("year"))
        genre = request.form.get("genre", "").strip()
        rating = parse_float(request.form.get("rating"))
        director_id = request.form.get("director_id") or None

        if not title:
            flash("Название фильма обязательно", "danger")
            return redirect(url_for("edit_movie", movie_id=movie_id))

        if not validate_year(year):
            flash("Год должен быть между 1888 и 2100", "danger")
            return redirect(url_for("edit_movie", movie_id=movie_id))

        if not validate_rating(rating):
            flash("Рейтинг должен быть от 0 до 10", "danger")
            return redirect(url_for("edit_movie", movie_id=movie_id))

        if director_id:
            ok = db.execute(
                "SELECT id FROM directors WHERE id = ? AND user_id = ?",
                (director_id, session["user_id"]),
            ).fetchone()
            if not ok:
                flash("Режиссёр не найден", "danger")
                return redirect(url_for("edit_movie", movie_id=movie_id))

        db.execute(
            "UPDATE movies SET title = ?, year = ?, genre = ?, rating = ?, director_id = ? "
            "WHERE id = ? AND user_id = ?",
            (title, year, genre, rating, director_id, movie_id, session["user_id"]),
        )
        db.commit()
        flash("Фильм обновлён", "success")
        return redirect(url_for("view_movie", movie_id=movie_id))

    return render_template("movie_form.html", movie=movie, directors=directors)


@login_required
def delete_movie(movie_id):
    db = get_db()
    movie = db.execute(
        "SELECT id FROM movies WHERE id = ? AND user_id = ?",
        (movie_id, session["user_id"]),
    ).fetchone()

    if movie is None:
        flash("Фильм не найден или у вас нет доступа", "danger")
        return redirect(url_for("index"))

    db.execute(
        "DELETE FROM movies WHERE id = ? AND user_id = ?",
        (movie_id, session["user_id"]),
    )
    db.commit()
    flash("Фильм удалён", "success")
    return redirect(url_for("index"))


@login_required
def directors():
    db = get_db()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        country = request.form.get("country", "").strip()

        if not name:
            flash("Имя режиссёра обязательно", "danger")
        else:
            exists = db.execute(
                "SELECT id FROM directors WHERE user_id = ? AND name = ?",
                (session["user_id"], name),
            ).fetchone()
            if exists:
                flash("Такой режиссёр уже есть в вашем списке", "danger")
            else:
                db.execute(
                    "INSERT INTO directors (user_id, name, country) VALUES (?, ?, ?)",
                    (session["user_id"], name, country),
                )
                db.commit()
                flash("Режиссёр добавлен", "success")

        return redirect(url_for("directors"))

    dirs = db.execute(
        """
        SELECT directors.*, COUNT(movies.id) AS movies_count
        FROM directors
        LEFT JOIN movies ON movies.director_id = directors.id
        WHERE directors.user_id = ?
        GROUP BY directors.id
        ORDER BY directors.name
        """,
        (session["user_id"],),
    ).fetchall()
    return render_template("directors.html", directors=dirs)


@login_required
def delete_director(director_id):
    db = get_db()
    d = db.execute(
        "SELECT id FROM directors WHERE id = ? AND user_id = ?",
        (director_id, session["user_id"]),
    ).fetchone()

    if d is None:
        flash("Режиссёр не найден", "danger")
        return redirect(url_for("directors"))

    db.execute(
        "DELETE FROM directors WHERE id = ? AND user_id = ?",
        (director_id, session["user_id"]),
    )
    db.commit()
    flash("Режиссёр удалён. Его фильмы остались без привязки.", "success")
    return redirect(url_for("directors"))




def create_app(test_config=None):
    app = Flask(__name__)

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-me"),
        DATABASE=os.path.join(BASE_DIR, "movies.db"),
        SCHEMA_FILE=os.path.join(BASE_DIR, "schema.sql"),
        SESSION_TYPE="filesystem",
        SESSION_PERMANENT=False,
        SESSION_USE_SIGNER=True,
        SESSION_FILE_DIR=os.path.join(BASE_DIR, "flask_session"),
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["SESSION_FILE_DIR"], exist_ok=True)
    Session(app)

    app.teardown_appcontext(close_db)

    app.add_url_rule("/register", "register", register, methods=["GET", "POST"])
    app.add_url_rule("/login", "login", login, methods=["GET", "POST"])
    app.add_url_rule("/logout", "logout", logout)
    app.add_url_rule("/", "index", index)
    app.add_url_rule("/movie/create", "create_movie", create_movie, methods=["GET", "POST"])
    app.add_url_rule("/movie/<int:movie_id>", "view_movie", view_movie)
    app.add_url_rule("/movie/<int:movie_id>/edit", "edit_movie", edit_movie, methods=["GET", "POST"])
    app.add_url_rule("/movie/<int:movie_id>/delete", "delete_movie", delete_movie, methods=["POST"])
    app.add_url_rule("/directors", "directors", directors, methods=["GET", "POST"])
    app.add_url_rule("/directors/<int:director_id>/delete", "delete_director", delete_director, methods=["POST"])

    return app


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(debug=True)