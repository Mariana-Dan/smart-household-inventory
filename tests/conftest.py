import os

os.environ["DATABASE_URL"] = "sqlite:///test.db"

import pytest

from app import app, db
from werkzeug.security import generate_password_hash

@pytest.fixture
def client():

    app.config["TESTING"] = True

    db.execute("DELETE FROM shopping_list")
    db.execute("DELETE FROM items")
    db.execute("DELETE FROM users")

    password_hash = generate_password_hash("testpassword")

    db.execute(
        """
        INSERT INTO users (username, hash)
        VALUES (?, ?)
        """,
        "testuser",
        password_hash
    )

    user = db.execute(
        """
        SELECT id
        FROM users
        WHERE username = ?
        """,
        "testuser"
    )


    with app.test_client() as client:

        with client.session_transaction() as session:
            session["user_id"] = user[0]["id"]

        yield client
@pytest.fixture
def anonymous_client(client):
    with client.session_transaction() as session:
        session.clear()

    return client