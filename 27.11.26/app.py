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
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")

app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_USE_SIGNER"] = True
app.config["SESSION_FILE_DIR"] = "./flask_session/"
Session(app)

DATABASE = "movies.db"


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
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Пожалуйста, войдите в систему", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def parse_int(value):
    """Пустая строка или мусор -> None, иначе int."""
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def parse_float(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None



@app.route("/register", methods=["GET", "POST"])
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


@app.route("/login", methods=["GET", "POST"])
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


@app.route("/logout")
def logout():
    session.clear()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("login"))



@app.route("/")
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


@app.route("/movie/create", methods=["GET", "POST"])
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

        if year is not None and (year < 1888 or year > 2100):
            flash("Год должен быть между 1888 и 2100", "danger")
            return redirect(url_for("create_movie"))

        if rating is not None and not (0 <= rating <= 10):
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


@app.route("/movie/<int:movie_id>")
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


@app.route("/movie/<int:movie_id>/edit", methods=["GET", "POST"])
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

        if year is not None and (year < 1888 or year > 2100):
            flash("Год должен быть между 1888 и 2100", "danger")
            return redirect(url_for("edit_movie", movie_id=movie_id))

        if rating is not None and not (0 <= rating <= 10):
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


@app.route("/movie/<int:movie_id>/delete", methods=["POST"])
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



@app.route("/directors", methods=["GET", "POST"])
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


@app.route("/directors/<int:director_id>/delete", methods=["POST"])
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


if __name__ == "__main__":
    init_db()
    app.run(debug=True)