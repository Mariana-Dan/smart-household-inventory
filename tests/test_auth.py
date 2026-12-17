
from app import db

def test_register_success_redirects_to_login(anonymous_client):
    response = anonymous_client.post(
        "/register",
        data={
            "username": "newuser",
            "password": "newpassword"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Registration successful! Please log in." in response.data
    assert b"Login" in response.data


def test_register_duplicate_username(anonymous_client):
    response = anonymous_client.post(
        "/register",
        data={
            "username": "testuser",
            "password": "anotherpassword"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Username already exists." in response.data


def test_login_success(anonymous_client):
    response = anonymous_client.post(
        "/login",
        data={
            "username": "testuser",
            "password": "testpassword"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Welcome back!" in response.data
    assert b"Welcome, testuser" in response.data


def test_login_invalid_password(anonymous_client):
    response = anonymous_client.post(
        "/login",
        data={
            "username": "testuser",
            "password": "wrongpassword"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Invalid username or password." in response.data


def test_register_rejects_empty_username(anonymous_client):
    response = anonymous_client.post(
        "/register",
        data={
            "username": "",
            "password": "newpassword",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Please enter a username" in response.data

    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "newuser",
    )

    assert len(user) == 0


def test_register_rejects_empty_password(anonymous_client):
    response = anonymous_client.post(
        "/register",
        data={
            "username": "newuser",
            "password": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Please enter a password" in response.data

    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "newuser",
    )

    assert len(user) == 0


def test_login_rejects_empty_username(anonymous_client):
    response = anonymous_client.post(
        "/login",
        data={
            "username": "",
            "password": "testpassword",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Please enter a username." in response.data


def test_login_rejects_empty_password(anonymous_client):
    response = anonymous_client.post(
        "/login",
        data={
            "username": "testuser",
            "password": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Please enter a password." in response.data


def test_login_rejects_unknown_username(anonymous_client):
    response = anonymous_client.post(
        "/login",
        data={
            "username": "unknownuser",
            "password": "somepassword",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Invalid username or password." in response.data
