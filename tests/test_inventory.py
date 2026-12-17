from datetime import datetime, timedelta

from app import db

def get_test_user_id():
    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "testuser"
    )
    return user[0]["id"]

def test_add_item_success(client):
    user_id = get_test_user_id()

    response = client.post(
        "/add",
        data={
            "name": "Milk",
            "category": "Food",
            "location": "Fridge",
            "quantity": "2",
            "expiry_date": "2027-06-01"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    items = db.execute(
        """
        SELECT name, category, location, quantity, expiry_date
        FROM items
        WHERE user_id = ? AND name = ?
        
        """,
        user_id,
        "Milk"
    )

    assert len(items) == 1
    assert items[0]["category"] == "Food"
    assert items[0]["location"] == "Fridge"
    assert items[0]["quantity"] == 2
    assert items[0]["expiry_date"] == "2027-06-01"

def test_add_item_rejects_empty_name(client):
    user_id = get_test_user_id()

    response = client.post(
        "/add",
        data={
            "name": "",
            "category": "Food",
            "location": "Fridge",
            "quantity": "1",
            "expiry_date": ""
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Please enter an item name." in response.data

    items = db.execute(
        "SELECT id FROM items WHERE user_id = ?",
        user_id
    )

    assert len(items) == 0

def test_add_item_rejects_invalid_quantity(client):
    response = client.post(
        "/add",
        data={
            "name": "Milk",
            "category": "Food",
            "location": "Fridge",
            "quantity": "abc",
            "expiry_date": ""
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Please enter a valid quantity." in response.data

def test_add_item_rejects_past_expiry_date(client):
    user_id = get_test_user_id()

    yesterday = (
        datetime.today().date() - timedelta(days=1)
    ).isoformat()

    response = client.post(
        "/add",
        data={
            "name": "Milk",
            "category": "Food",
            "location": "Fridge",
            "quantity": "1",
            "expiry_date": yesterday
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Expiry date cannot be in the past." in response.data

    items = db.execute(
        "SELECT id FROM items WHERE user_id = ?",
        user_id
    )

    assert len(items) == 0

def test_edit_item_updates_fields_and_expiry_date(client):
    user_id = get_test_user_id()

    item_id = db.execute(
        """
        INSERT INTO items
        (user_id, name, category, location, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        user_id,
        "Milk",
        "Food",
        "Fridge",
        1,
        "2027-01-01"
    )

    response = client.post(
        f"/edit/{item_id}",
       data={
            "name": "Oat Milk",
            "category": "Food",
            "location": "Pantry",
            "quantity": "3",
            "expiry_date": "2028-03-15"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    item = db.execute(
        "SELECT * FROM items WHERE id = ? AND user_id = ?",
        item_id,
        user_id
    )

    assert len(item) == 1
    assert item[0]["name"] == "Oat Milk"
    assert item[0]["location"] == "Pantry"
    assert item[0]["quantity"] == 3
    assert item[0]["expiry_date"] == "2028-03-15"

def test_delete_item_success(client):
    user_id = get_test_user_id()

    item_id = db.execute(
        """
        INSERT INTO items
        (user_id, name, category, location, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        user_id,
        "Milk",
        "Food",
        "Fridge",
        1,
        "2027-06-01"
    )

    response = client.post(
        f"/delete/{item_id}",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Item was removed from your list." in response.data

    items = db.execute(
        "SELECT id FROM items WHERE id = ?",
        item_id
    )

    assert len(items) == 0

def test_user_cannot_delete_another_users_item(client):
    db.execute(
        """
        INSERT INTO USERS (username, hash)
        VALUES (?, ?)
        """,
        "otheruser",
        "unused-test-hash"
    )

    other_user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "otheruser"
    )
    other_user_id = other_user[0]["id"]

    item_id = db.execute(
        """
        INSERT INTO items
        (user_id, name, category, location, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        other_user_id,
        "Private Item",
        "Food",
        "Pantry",
        1,
        "2027-06-01"
    )

    response = client.post(
        f"/delete/{item_id}",
        follow_redirects=True
    )

    assert response.status_code == 200

    items = db.execute(
        "SELECT id FROM items WHERE id = ? AND user_id = ?",
        item_id,
        other_user_id
    )

    assert len(items) == 1

def test_add_rejects_expiry_date_too_far_in_the_future(client):
    from datetime import date, timedelta
    from app import db

    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "testuser",
    )
    user_id = user[0]["id"]

    far_future_date = (
        date.today() + timedelta(days=3651)
    ).isoformat()

    client.post(
        "/add",
        data={
            "name": "Far Future Product",
            "category": "Food",
            "location": "Pantry",
            "quantity": "1",
            "expiry_date": far_future_date,
        },
        follow_redirects=True,
    )

    items = db.execute(
        """
        SELECT id
        FROM items
        WHERE user_id = ? AND name = ?
        """,
        user_id,
        "Far Future Product",
    )

    assert len(items) == 0

def test_user_cannot_edit_another_users_inventory_item(client):
    from app import db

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

    item_id = db.execute(
        """
        INSERT INTO items
            (user_id, name, category, location, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        other_user_id,
        "Private Product",
        "Food",
        "Pantry",
        2,
        "2027-06-01"
    )

    client.post(
         f"/edit/{item_id}",
        data={
            "name": "Changed Product",
            "category": "Cleaning",
            "location": "Fridge",
            "quantity": "5",
            "expiry_date": "2027-06-01",
        }
    )

    item = db.execute(
        """
        SELECT name, category, location, quantity
        FROM items
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        other_user_id,
    )

    assert len(item) == 1
    assert item[0]["name"] == "Private Product"
    assert item[0]["category"] == "Food"
    assert item[0]["location"] == "Pantry"
    assert item[0]["quantity"] == 2
