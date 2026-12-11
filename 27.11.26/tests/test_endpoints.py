from werkzeug.security import check_password_hash


def test_login_page_get(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert "Вход" in response.get_data(as_text=True)


def test_protected_index_redirects_anonymous(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_register_post_success_creates_user(client, db):
    response = client.post(
        "/register",
        data={"username": "newuser", "password": "newpass"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    row = db.execute(
        "SELECT username, password_hash FROM users WHERE username = ?",
        ("newuser",),
    ).fetchone()

    assert row is not None
    assert row["username"] == "newuser"
    assert row["password_hash"] != "newpass"
    assert check_password_hash(row["password_hash"], "newpass")


def test_register_duplicate_does_not_create_user(client, db):
    before = db.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]

    response = client.post(
        "/register",
        data={"username": "alice", "password": "whatever"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "уже существует" in response.get_data(as_text=True)

    after = db.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    assert after == before


def test_login_success_sets_session(client):
    response = client.post(
        "/login",
        data={"username": "alice", "password": "TestPassword123"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with client.session_transaction() as sess:
        assert sess["user_id"] == 1
        assert sess["username"] == "alice"


def test_login_invalid_does_not_set_session(client):
    response = client.post(
        "/login",
        data={"username": "alice", "password": "wrong"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Неверное имя пользователя или пароль" in response.get_data(as_text=True)

    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_get_movie_owner(auth_client):
    response = auth_client.get("/movie/1")
    assert response.status_code == 200

    text = response.get_data(as_text=True)
    assert "Inception" in text
    assert "Christopher Nolan" in text


def test_get_movie_foreign_access_denied(auth_client):
    response = auth_client.get("/movie/2", follow_redirects=True)
    assert response.status_code == 200

    text = response.get_data(as_text=True)
    assert "нет доступа" in text
    assert "Bob Movie" not in text


def test_get_missing_movie(auth_client):
    response = auth_client.get("/movie/9999", follow_redirects=True)
    assert response.status_code == 200
    assert "не найден" in response.get_data(as_text=True)


def test_create_movie_success(auth_client, db):
    response = auth_client.post(
        "/movie/create",
        data={
            "title": "Dunkirk",
            "year": "2017",
            "genre": "war",
            "rating": "7.9",
            "director_id": "1",
        },
        follow_redirects=False,
    )
    assert response.status_code == 302

    row = db.execute(
        "SELECT * FROM movies WHERE title = ?", ("Dunkirk",)
    ).fetchone()

    assert row is not None
    assert row["user_id"] == 1
    assert row["year"] == 2017
    assert row["rating"] == 7.9


def test_create_movie_invalid_year_not_created(auth_client, db):
    before = db.execute("SELECT COUNT(*) AS c FROM movies").fetchone()["c"]

    response = auth_client.post(
        "/movie/create",
        data={"title": "Bad Year", "year": "1800"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Год должен быть между 1888 и 2100" in response.get_data(as_text=True)

    after = db.execute("SELECT COUNT(*) AS c FROM movies").fetchone()["c"]
    assert after == before


def test_create_movie_invalid_rating_not_created(auth_client, db):
    before = db.execute("SELECT COUNT(*) AS c FROM movies").fetchone()["c"]

    response = auth_client.post(
        "/movie/create",
        data={"title": "Bad Rating", "rating": "11"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Рейтинг должен быть от 0 до 10" in response.get_data(as_text=True)

    after = db.execute("SELECT COUNT(*) AS c FROM movies").fetchone()["c"]
    assert after == before


def test_edit_movie_success(auth_client, db):
    response = auth_client.post(
        "/movie/1/edit",
        data={
            "title": "Inception Updated",
            "year": "2010",
            "genre": "sci-fi",
            "rating": "9.0",
            "director_id": "1",
        },
        follow_redirects=False,
    )
    assert response.status_code == 302

    row = db.execute(
        "SELECT title, rating FROM movies WHERE id = 1"
    ).fetchone()

    assert row["title"] == "Inception Updated"
    assert row["rating"] == 9.0


def test_edit_foreign_movie_denied(auth_client, db):
    response = auth_client.post(
        "/movie/2/edit",
        data={"title": "Hacked"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    row = db.execute("SELECT title FROM movies WHERE id = 2").fetchone()
    assert row["title"] == "Bob Movie"


def test_delete_movie_success(auth_client, db):
    response = auth_client.post("/movie/1/delete", follow_redirects=False)
    assert response.status_code == 302

    row = db.execute("SELECT id FROM movies WHERE id = 1").fetchone()
    assert row is None


def test_delete_foreign_movie_denied(auth_client, db):
    response = auth_client.post("/movie/2/delete", follow_redirects=False)
    assert response.status_code == 302

    row = db.execute("SELECT id FROM movies WHERE id = 2").fetchone()
    assert row is not None


def test_directors_page(auth_client):
    response = auth_client.get("/directors")
    assert response.status_code == 200

    text = response.get_data(as_text=True)
    assert "Christopher Nolan" in text
    assert "Bob Director" not in text


def test_create_director_success(auth_client, db):
    response = auth_client.post(
        "/directors",
        data={"name": "Denis Villeneuve", "country": "Canada"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    row = db.execute(
        "SELECT * FROM directors WHERE name = ?", ("Denis Villeneuve",)
    ).fetchone()

    assert row is not None
    assert row["user_id"] == 1


def test_create_duplicate_director_not_created(auth_client, db):
    before = db.execute("SELECT COUNT(*) AS c FROM directors").fetchone()["c"]

    response = auth_client.post(
        "/directors",
        data={"name": "Christopher Nolan"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "уже есть" in response.get_data(as_text=True)

    after = db.execute("SELECT COUNT(*) AS c FROM directors").fetchone()["c"]
    assert after == before