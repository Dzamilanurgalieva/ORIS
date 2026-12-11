import sqlite3
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

from app import create_app, get_db, init_db

BASE_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def password_hash():
    return generate_password_hash("TestPassword123")


@pytest.fixture
def app(tmp_path, password_hash):
    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE": str(tmp_path / "test.sqlite3"),
        "SCHEMA_FILE": str(BASE_DIR / "schema.sql"),
        "SESSION_FILE_DIR": str(tmp_path / "sessions"),
    })

    with application.app_context():
        init_db()
        db = get_db()

        db.executemany(
            "INSERT INTO users (id, username, password_hash) VALUES (?, ?, ?)",
            [
                (1, "alice", password_hash),
                (2, "bob", password_hash),
            ],
        )

        db.executemany(
            "INSERT INTO directors (id, user_id, name, country) VALUES (?, ?, ?, ?)",
            [
                (1, 1, "Christopher Nolan", "UK"),
                (2, 2, "Bob Director", "USA"),
            ],
        )

        db.executemany(
            "INSERT INTO movies (id, user_id, director_id, title, year, genre, rating) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (1, 1, 1, "Inception", 2010, "sci-fi", 8.8),
                (2, 2, 2, "Bob Movie", 2020, "drama", 7.0),
                (3, 1, 1, "Interstellar", 2014, "sci-fi", 8.6),
            ],
        )
        db.commit()

    yield application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    with app.app_context():
        yield get_db()


@pytest.fixture
def auth_client(client):
    response = client.post(
        "/login",
        data={"username": "alice", "password": "TestPassword123"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    return client