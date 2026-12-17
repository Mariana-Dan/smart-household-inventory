
from datetime import date, timedelta

from app import db


def get_test_user_id():
    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "testuser",
    )
    return user[0]["id"]


def add_dashboard_item(
    name,
    quantity=1,
    expiry_date="",
    created_at="2026-01-01 10:00:00",
):
    db.execute(
        """
        INSERT INTO items
            (user_id, name, category, location, quantity,
             expiry_date, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        get_test_user_id(),
        name,
        "Food",
        "Pantry",
        quantity,
        expiry_date,
        created_at,
    )


def test_home_clears_expired_session(client):
    with client.session_transaction() as session:
        session["user_id"] = 999999

    response = client.get("/")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    with client.session_transaction() as session:
        assert "user_id" not in session


def test_sort_by_oldest(client):
    add_dashboard_item(
        "Newest Product",
        created_at="2026-02-01 10:00:00",
    )
    add_dashboard_item(
        "Oldest Product",
        created_at="2026-01-01 10:00:00",
    )

    response = client.get(
        "/",
        query_string={"sort": "oldest"},
    )

    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert html.index("Oldest Product") < html.index("Newest Product")


def test_sort_by_expiry_date(client):
    add_dashboard_item(
        "Later Expiry",
        expiry_date="2027-12-01",
    )
    add_dashboard_item(
        "Earlier Expiry",
        expiry_date="2027-03-01",
    )

    response = client.get(
        "/",
        query_string={"sort": "expiry"},
    )

    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert html.index("Earlier Expiry") < html.index("Later Expiry")


def test_sort_by_quantity(client):
    add_dashboard_item("Small Quantity", quantity=1)
    add_dashboard_item("Large Quantity", quantity=10)

    response = client.get(
        "/",
        query_string={"sort": "quantity"},
    )

    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert html.index("Large Quantity") < html.index("Small Quantity")


def test_inventory_expiry_statuses(client):
    today = date.today()

    add_dashboard_item(
        "Expired Product",
        expiry_date=(today - timedelta(days=1)).isoformat(),
    )

    add_dashboard_item(
        "Soon Product",
        expiry_date=(today + timedelta(days=2)).isoformat(),
    )

    add_dashboard_item(
        "Fresh Product",
        expiry_date=(today + timedelta(days=10)).isoformat(),
    )

    add_dashboard_item("No Expiry Product")

    response = client.get("/")

    html = response.get_data(as_text=True).lower()

    assert response.status_code == 200
    assert "expired" in html
    assert "soon" in html

    assert "expired product" in html
    assert "soon product" in html
    assert "fresh product" in html
    assert "no expiry product" in html
