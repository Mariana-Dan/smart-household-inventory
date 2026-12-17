
from datetime import date, timedelta

import pytest

from app import db


def get_test_user_id():
    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "testuser",
    )
    return user[0]["id"]


def add_inventory_item():
    user_id = get_test_user_id()

    db.execute(
        """
        INSERT INTO items
            (user_id, name, category, location, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        user_id,
        "Original Product",
        "Food",
        "Pantry",
        2,
        "2027-06-01",
    )

    item = db.execute(
        """
        SELECT id FROM items
        WHERE user_id = ? AND name = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        user_id,
        "Original Product",
    )

    return item[0]["id"]


@pytest.mark.parametrize(
    "invalid_case",
    [
        "empty_name",
        "invalid_quantity",
        "zero_quantity",
        "empty_location",
        "invalid_date",
        "past_date",
        "far_future_date",
    ],
)
def test_edit_inventory_rejects_invalid_input(client, invalid_case):
    item_id = add_inventory_item()

    data = {
        "name": "Original Product",
        "category": "Food",
        "location": "Pantry",
        "quantity": "2",
        "expiry_date": "2027-06-01",
    }

    if invalid_case == "empty_name":
        data["name"] = ""

    elif invalid_case == "invalid_quantity":
        data["quantity"] = "abc"

    elif invalid_case == "zero_quantity":
        data["quantity"] = "0"

    elif invalid_case == "empty_location":
        data["location"] = ""

    elif invalid_case == "invalid_date":
        data["expiry_date"] = "not-a-date"

    elif invalid_case == "past_date":
        data["expiry_date"] = (
            date.today() - timedelta(days=1)
        ).isoformat()

    elif invalid_case == "far_future_date":
        data["expiry_date"] = (
            date.today() + timedelta(days=3651)
        ).isoformat()

    response = client.post(
        f"/edit/{item_id}",
        data=data,
    )

    assert response.status_code == 302

    item = db.execute(
        """
        SELECT name, category, location, quantity, expiry_date
        FROM items
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        get_test_user_id(),
    )

    assert len(item) == 1
    assert item[0]["name"] == "Original Product"
    assert item[0]["category"] == "Food"
    assert item[0]["location"] == "Pantry"
    assert item[0]["quantity"] == 2
    assert item[0]["expiry_date"] == "2027-06-01"


def test_edit_inventory_accepts_empty_expiry_date(client):
    item_id = add_inventory_item()

    response = client.post(
        f"/edit/{item_id}",
        data={
            "name": "Original Product",
            "category": "Food",
            "location": "Pantry",
            "quantity": "2",
            "expiry_date": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    item = db.execute(
        """
        SELECT expiry_date
        FROM items
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        get_test_user_id(),
    )

    assert len(item) == 1
    assert item[0]["expiry_date"] == ""
