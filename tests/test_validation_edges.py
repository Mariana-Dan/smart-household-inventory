
from datetime import date, timedelta

from app import db


def get_test_user_id():
    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "testuser",
    )
    return user[0]["id"]


def add_shopping_test_item(name, quantity=1):
    user_id = get_test_user_id()

    db.execute(
        """
        INSERT INTO shopping_list
            (user_id, item_name, category, quantity, purchased)
        VALUES (?, ?, ?, ?, ?)
        """,
        user_id,
        name,
        "Food",
        quantity,
        0,
    )

    item = db.execute(
        """
        SELECT id FROM shopping_list
        WHERE user_id = ? AND item_name = ?
        ORDER BY id DESC LIMIT 1
        """,
        user_id,
        name,
    )

    return item[0]["id"]


# 1. Inventory: validation when adding an item

def test_add_rejects_zero_quantity(client):
    user_id = get_test_user_id()

    client.post(
        "/add",
        data={
            "name": "Invalid Product",
            "category": "Food",
            "location": "Pantry",
            "quantity": "0",
            "expiry_date": "",
        },
        follow_redirects=True,
    )

    items = db.execute(
        "SELECT id FROM items WHERE user_id = ? AND name = ?",
        user_id,
        "Invalid Product",
    )

    assert len(items) == 0


def test_add_rejects_empty_location(client):
    user_id = get_test_user_id()

    client.post(
        "/add",
        data={
            "name": "Product Without Location",
            "category": "Food",
            "location": "",
            "quantity": "1",
            "expiry_date": "",
        },
        follow_redirects=True,
    )

    items = db.execute(
        "SELECT id FROM items WHERE user_id = ? AND name = ?",
        user_id,
        "Product Without Location",
    )

    assert len(items) == 0


def test_add_rejects_invalid_expiry_date(client):
    user_id = get_test_user_id()

    client.post(
        "/add",
        data={
            "name": "Invalid Date Product",
            "category": "Food",
            "location": "Pantry",
            "quantity": "1",
            "expiry_date": "not-a-date",
        },
        follow_redirects=True,
    )

    items = db.execute(
        "SELECT id FROM items WHERE user_id = ? AND name = ?",
        user_id,
        "Invalid Date Product",
    )

    assert len(items) == 0


def test_add_accepts_empty_expiry_date(client):
    user_id = get_test_user_id()

    response = client.post(
        "/add",
        data={
            "name": "No Expiry Product",
            "category": "Food",
            "location": "Pantry",
            "quantity": "1",
            "expiry_date": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    item = db.execute(
        """
        SELECT expiry_date
        FROM items
        WHERE user_id = ? AND name = ?
        """,
        user_id,
        "No Expiry Product",
    )

    assert len(item) == 1
    assert item[0]["expiry_date"] in ("", None)


# 2. Shopping list: quantity validation

def test_shopping_add_rejects_non_numeric_quantity(client):
    user_id = get_test_user_id()

    client.post(
        "/shopping/add",
        data={
            "item_name": "Invalid Quantity Bread",
            "quantity": "abc",
            "category": "Food",
        },
        follow_redirects=True,
    )

    items = db.execute(
        """
        SELECT id FROM shopping_list
        WHERE user_id = ? AND item_name = ?
        """,
        user_id,
        "Invalid Quantity Bread",
    )

    assert len(items) == 0


# 3. Shopping list: editing validation

def test_edit_shopping_rejects_empty_name(client):
    item_id = add_shopping_test_item("Original Milk", quantity=2)

    client.post(
        f"/edit-shopping/{item_id}",
        data={
            "item_name": "",
            "quantity": "2",
            "category": "Food",
        },
        follow_redirects=True,
    )

    item = db.execute(
        """
        SELECT item_name, quantity
        FROM shopping_list
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        get_test_user_id(),
    )

    assert len(item) == 1
    assert item[0]["item_name"] == "Original Milk"
    assert item[0]["quantity"] == 2


def test_edit_shopping_rejects_non_numeric_quantity(client):
    item_id = add_shopping_test_item("Original Bread", quantity=2)

    client.post(
        f"/edit-shopping/{item_id}",
        data={
            "item_name": "Changed Bread",
            "quantity": "abc",
            "category": "Food",
        },
        follow_redirects=True,
    )

    item = db.execute(
        """
        SELECT item_name, quantity
        FROM shopping_list
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        get_test_user_id(),
    )

    assert len(item) == 1
    assert item[0]["item_name"] == "Original Bread"
    assert item[0]["quantity"] == 2


# 4. Moving shopping items to inventory: date validation

def test_add_to_inventory_rejects_invalid_date_format(client):
    item_id = add_shopping_test_item("Yogurt")

    client.post(
        f"/add-to-inventory/{item_id}",
        data={
            "location": "Fridge",
            "expiry_date": "not-a-date",
        },
        follow_redirects=True,
    )

    remaining = db.execute(
        "SELECT id FROM shopping_list WHERE id = ?",
        item_id,
    )

    inventory = db.execute(
        """
        SELECT id FROM items
        WHERE user_id = ? AND name = ?
        """,
        get_test_user_id(),
        "Yogurt",
    )

    assert len(remaining) == 1
    assert len(inventory) == 0


def test_add_to_inventory_rejects_far_future_date(client):
    item_id = add_shopping_test_item("Fresh Milk")

    future_date = (
        date.today() + timedelta(days=3651)
    ).isoformat()

    client.post(
        f"/add-to-inventory/{item_id}",
        data={
            "location": "Fridge",
            "expiry_date": future_date,
        },
        follow_redirects=True,
    )

    remaining = db.execute(
        "SELECT id FROM shopping_list WHERE id = ?",
        item_id,
    )

    inventory = db.execute(
        """
        SELECT id FROM items
        WHERE user_id = ? AND name = ?
        """,
        get_test_user_id(),
        "Fresh Milk",
    )

    assert len(remaining) == 1
    assert len(inventory) == 0


# 5. Moving shopping items: invalid stored quantity

def test_add_to_inventory_rejects_non_numeric_stored_quantity(client):
    item_id = add_shopping_test_item(
        "Invalid Stored Quantity",
        quantity="abc",
    )

    client.post(
        f"/add-to-inventory/{item_id}",
        data={
            "location": "Pantry",
            "expiry_date": "",
        },
        follow_redirects=True,
    )

    remaining = db.execute(
        "SELECT id FROM shopping_list WHERE id = ?",
        item_id,
    )

    inventory = db.execute(
        """
        SELECT id FROM items
        WHERE user_id = ? AND name = ?
        """,
        get_test_user_id(),
        "Invalid Stored Quantity",
    )

    assert len(remaining) == 1
    assert len(inventory) == 0


def test_add_to_inventory_rejects_zero_stored_quantity(client):
    item_id = add_shopping_test_item(
        "Zero Quantity Product",
        quantity=0,
    )

    client.post(
        f"/add-to-inventory/{item_id}",
        data={
            "location": "Pantry",
            "expiry_date": "",
        },
        follow_redirects=True,
    )

    remaining = db.execute(
        "SELECT id FROM shopping_list WHERE id = ?",
        item_id,
    )

    inventory = db.execute(
        """
        SELECT id FROM items
        WHERE user_id = ? AND name = ?
        """,
        get_test_user_id(),
        "Zero Quantity Product",
    )

    assert len(remaining) == 1
    assert len(inventory) == 0
