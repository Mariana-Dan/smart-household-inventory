from app import db

def get_test_user_id():
    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "testuser",
    )
    return user[0]["id"]

def test_add_to_shopping_success(client):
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
        2,
        "",
    )

    item = db.execute(
        """
        SELECT id FROM items
        WHERE user_id = ? AND name = ?
        """,
        user_id,
        "Oat Milk",
    )
    item_id = item[0]["id"]

    response = client.get(
        f"/add_to_shopping/{item_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Oat Milk was added to your shopping list." in response.data

    shopping_item = db.execute(
        """
        SELECT item_name, category
        FROM shopping_list
        WHERE user_id = ?
        """,
        user_id,
    )

    assert len(shopping_item) == 1
    assert shopping_item[0]["item_name"] == "Oat Milk"
    assert shopping_item[0]["category"] == "Food"

def test_add_to_shopping_rejects_another_users_item(client):
    user_id = get_test_user_id()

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

    db.execute(
        """
        INSERT INTO items
            (user_id, name, category, location, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        other_user_id,
        "Private Product",
        "Food",
        "Pantry",
        1,
        "",
    )

    item = db.execute(
        """
        SELECT id FROM items
        WHERE user_id = ? AND name = ?
        """,
        other_user_id,
        "Private Product",
    )
    item_id = item[0]["id"]

    response = client.get(
        f"/add_to_shopping/{item_id}",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Item not found." in response.data

    shopping_items = db.execute(
        "SELECT id FROM shopping_list WHERE user_id = ?",
        user_id,
    )

    assert len(shopping_items) == 0

def test_edit_inventory_get_displays_item_and_handles_missing_id(client):
    user_id = get_test_user_id()

    db.execute(
        """
        INSERT INTO items
            (user_id, name, category, location, quantity, expiry_date)
            VALUES (?, ?, ?, ?, ?, ?)
        """,
        user_id,
        "Rice",
        "Food",
        "Pantry",
        2,
        "",
    )

    item = db.execute(
        """
        SELECT id FROM items
        WHERE user_id = ? AND name = ?
        """,
        user_id,
        "Rice",
    )
    item_id = item[0]["id"]

    response = client.get(f"/edit/{item_id}")

    assert response.status_code == 200
    assert b"Rice" in response.data

    missing_id = db.execute(
        "SELECT COALESCE(MAX(id), 0) + 1 AS id FROM items"
    )[0]["id"]

    response = client.get(f"/edit/{missing_id}")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")

def test_edit_shopping_get_displays_item_and_handles_missing_id(client):
    user_id = get_test_user_id()

    db.execute(
        """
        INSERT INTO shopping_list
            (user_id, item_name, category, quantity, purchased)
        VALUES (?, ?, ?, ?, ?)
        """,
        user_id,
        "Milk",
        "Food",
        1,
        0,
    )

    item = db.execute(
        """
        SELECT id FROM shopping_list
        WHERE user_id = ? AND item_name = ?
        """,
        user_id,
        "Milk",
    )
    item_id = item[0]["id"]

    # Existing shopping item should open the edit page.
    response = client.get(f"/edit-shopping/{item_id}")

    assert response.status_code == 200
    assert b"Milk" in response.data

    # Missing item should redirect to the shopping list.
    missing_id = db.execute(
        "SELECT COALESCE(MAX(id), 0) + 1 AS id FROM shopping_list"
    )[0]["id"]

    response = client.get(f"/edit-shopping/{missing_id}")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/shopping-list")