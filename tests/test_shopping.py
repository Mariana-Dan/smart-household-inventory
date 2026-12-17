
from datetime import date, timedelta

from app import db


def get_test_user_id():
    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "testuser",
    )
    return user[0]["id"]


def add_shopping_item(
    item_name,
    quantity=1,
    category="Food",
    purchased=0,
    user_id=None,
):
    if user_id is None:
        user_id = get_test_user_id()

    db.execute(
        """
        INSERT INTO shopping_list
            (user_id, item_name, category, quantity, purchased)
        VALUES (?, ?, ?, ?, ?)
        """,
        user_id,
        item_name,
        category,
        quantity,
        purchased,
    )

    item = db.execute(
        """
        SELECT id
        FROM shopping_list
        WHERE user_id = ? AND item_name = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        user_id,
        item_name,
    )

    return item[0]["id"]


# 1. Додавання покупки

def test_shopping_add_success(client):
    response = client.post(
        "/shopping/add",
        data={
            "item_name": "Wholegrain Bread",
            "quantity": "2",
            "category": "Food",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    items = db.execute(
        """
        SELECT item_name, quantity, category
        FROM shopping_list
        WHERE user_id = ?
        """,
        get_test_user_id(),
    )

    assert len(items) == 1
    assert items[0]["item_name"] == "Wholegrain Bread"
    assert items[0]["quantity"] == 2
    assert items[0]["category"] == "Food"


def test_shopping_add_rejects_empty_name(client):
    client.post(
        "/shopping/add",
        data={
            "item_name": "",
            "quantity": "1",
            "category": "Food",
        },
        follow_redirects=True,
    )

    items = db.execute(
        "SELECT id FROM shopping_list WHERE user_id = ?",
        get_test_user_id(),
    )

    assert len(items) == 0


def test_shopping_add_rejects_invalid_quantity(client):
    client.post(
        "/shopping/add",
        data={
            "item_name": "Bread",
            "quantity": "0",
            "category": "Food",
        },
        follow_redirects=True,
    )

    items = db.execute(
        "SELECT id FROM shopping_list WHERE user_id = ?",
        get_test_user_id(),
    )

    assert len(items) == 0


# 2. Редагування покупки

def test_edit_shopping_updates_item(client):
    item_id = add_shopping_item("Bread", quantity=1)

    response = client.post(
        f"/edit-shopping/{item_id}",
        data={
            "item_name": "Wholegrain Bread",
            "quantity": "3",
            "category": "Food",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    item = db.execute(
        """
        SELECT item_name, quantity, category
        FROM shopping_list
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        get_test_user_id(),
    )

    assert len(item) == 1
    assert item[0]["item_name"] == "Wholegrain Bread"
    assert item[0]["quantity"] == 3
    assert item[0]["category"] == "Food"


def test_edit_shopping_rejects_invalid_quantity(client):
    item_id = add_shopping_item("Bread", quantity=2)

    client.post(
        f"/edit-shopping/{item_id}",
        data={
            "item_name": "Bread",
            "quantity": "0",
            "category": "Food",
        },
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
    assert item[0]["item_name"] == "Bread"
    assert item[0]["quantity"] == 2


# 3. Позначення покупки придбаною

def test_toggle_shopping_changes_purchased_status(client):
    item_id = add_shopping_item(
        "Milk",
        quantity=1,
        purchased=0,
    )

    response = client.post(f"/toggle-shopping/{item_id}")

    assert response.status_code == 302

    item = db.execute(
        """
        SELECT purchased
        FROM shopping_list
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        get_test_user_id(),
    )

    assert len(item) == 1
    assert item[0]["purchased"] == 1


# 4. Видалення окремої покупки

def test_delete_shopping_item_removes_only_selected_item(client):
    item_to_delete = add_shopping_item("Oat Milk")
    add_shopping_item("Bread")

    response = client.post(
        f"/delete_shopping/{item_to_delete}"
    )

    assert response.status_code == 302

    deleted_item = db.execute(
        "SELECT id FROM shopping_list WHERE id = ?",
        item_to_delete,
    )

    remaining_items = db.execute(
        """
        SELECT item_name
        FROM shopping_list
        WHERE user_id = ?
        """,
        get_test_user_id(),
    )

    assert len(deleted_item) == 0
    assert len(remaining_items) == 1
    assert remaining_items[0]["item_name"] == "Bread"


# 5. Очищення вже придбаних товарів

def test_clear_purchased_removes_only_purchased_items(client):
    add_shopping_item("Oat Milk", purchased=1)
    add_shopping_item("Bread", purchased=0)

    response = client.post("/clear-purchased")

    assert response.status_code == 302

    remaining_items = db.execute(
        """
        SELECT item_name, purchased
        FROM shopping_list
        WHERE user_id = ?
        """,
        get_test_user_id(),
    )

    assert len(remaining_items) == 1
    assert remaining_items[0]["item_name"] == "Bread"
    assert remaining_items[0]["purchased"] == 0


# 6. Перенесення покупки до інвентарю

def test_add_to_inventory_creates_item(client):
    item_id = add_shopping_item(
        "Oat Milk",
        quantity=2,
        category="Food",
    )

    response = client.post(
        f"/add-to-inventory/{item_id}",
        data={
            "location": "Fridge",
            "expiry_date": "",
        },
    )

    assert response.status_code == 302

    inventory_items = db.execute(
        """
        SELECT name, category, location, quantity
        FROM items
        WHERE user_id = ? AND name = ?
        """,
        get_test_user_id(),
        "Oat Milk",
    )

    assert len(inventory_items) == 1
    assert inventory_items[0]["name"] == "Oat Milk"
    assert inventory_items[0]["category"] == "Food"
    assert inventory_items[0]["location"] == "Fridge"
    assert inventory_items[0]["quantity"] == 2

    shopping_item = db.execute(
        "SELECT id FROM shopping_list WHERE id = ?",
        item_id,
    )

    assert len(shopping_item) == 0


def test_add_to_inventory_merges_matching_item(client):
    user_id = get_test_user_id()

    db.execute(
        """
        INSERT INTO items
            (user_id, name, category, location, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        user_id,
        "Oat Milk",
        "Food",
        "Fridge",
        3,
        "",
    )

    item_id = add_shopping_item(
        "Oat Milk",
        quantity=2,
        category="Food",
    )

    response = client.post(
        f"/add-to-inventory/{item_id}",
        data={
            "location": "Fridge",
            "expiry_date": "",
        },
    )

    assert response.status_code == 302

    inventory_items = db.execute(
        """
        SELECT quantity
        FROM items
        WHERE user_id = ?
          AND name = ?
          AND location = ?
          AND expiry_date = ?
        """,
        user_id,
        "Oat Milk",
        "Fridge",
        "",
    )

    assert len(inventory_items) == 1
    assert inventory_items[0]["quantity"] == 5

    shopping_item = db.execute(
        "SELECT id FROM shopping_list WHERE id = ?",
        item_id,
    )

    assert len(shopping_item) == 0


# 7. Перевірка локації та терміну придатності

def test_add_to_inventory_requires_location(client):
    item_id = add_shopping_item("Oat Milk")

    response = client.post(
        f"/add-to-inventory/{item_id}",
        data={
            "location": "",
            "expiry_date": "",
        },
    )

    assert response.status_code == 302

    remaining = db.execute(
        "SELECT id FROM shopping_list WHERE id = ?",
        item_id,
    )

    inventory = db.execute(
        "SELECT id FROM items WHERE user_id = ?",
        get_test_user_id(),
    )

    assert len(remaining) == 1
    assert len(inventory) == 0


def test_add_to_inventory_rejects_past_expiry_date(client):
    item_id = add_shopping_item(
        "Yogurt",
        quantity=1,
    )

    yesterday = (date.today() - timedelta(days=1)).isoformat()

    response = client.post(
        f"/add-to-inventory/{item_id}",
        data={
            "location": "Fridge",
            "expiry_date": yesterday,
        },
    )

    assert response.status_code == 302

    remaining = db.execute(
        "SELECT id FROM shopping_list WHERE id = ?",
        item_id,
    )

    inventory = db.execute(
        """
        SELECT id
        FROM items
        WHERE user_id = ? AND name = ?
        """,
        get_test_user_id(),
        "Yogurt",
    )

    assert len(remaining) == 1
    assert len(inventory) == 0


# 8. Захист покупок іншого користувача

def test_user_cannot_modify_another_users_shopping_item(client):
    db.execute(
        "INSERT INTO users (username, hash) VALUES (?, ?)",
        "otheruser",
        "dummy-hash",
    )

    other_user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "otheruser",
    )
    other_user_id = other_user[0]["id"]

    item_id = add_shopping_item(
        "Private Item",
        quantity=1,
        purchased=0,
        user_id=other_user_id,
    )

    # Спроба редагування
    client.post(
        f"/edit-shopping/{item_id}",
        data={
            "item_name": "Changed Item",
            "quantity": "5",
            "category": "Food",
        },
    )

    # Спроба видалення
    client.post(f"/delete_shopping/{item_id}")

    # Спроба зміни статусу
    client.post(f"/toggle-shopping/{item_id}")

    # Спроба перенесення до інвентарю
    client.post(
        f"/add-to-inventory/{item_id}",
        data={
            "location": "Pantry",
            "expiry_date": "",
        },
    )

    unchanged_item = db.execute(
        """
        SELECT item_name, quantity, purchased
        FROM shopping_list
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        other_user_id,
    )

    assert len(unchanged_item) == 1
    assert unchanged_item[0]["item_name"] == "Private Item"
    assert unchanged_item[0]["quantity"] == 1
    assert unchanged_item[0]["purchased"] == 0

    user_inventory = db.execute(
        "SELECT id FROM items WHERE user_id = ?",
        get_test_user_id(),
    )

    assert len(user_inventory) == 0

