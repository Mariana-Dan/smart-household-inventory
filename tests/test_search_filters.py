from app import db


def add_test_item(
    name,
    category="Food",
    location="Pantry",
    quantity=1,
    expiry_date=None,
):
    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        "testuser",
    )

    db.execute(
        """
        INSERT INTO items
            (user_id, name, category, location, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        user[0]["id"],
        name,
        category,
        location,
        quantity,
        expiry_date,
    )


def test_search_filters_items_by_name(client):
    add_test_item("Oat Milk")
    add_test_item("Dish Soap", category="Cleaning")

    response = client.get("/", query_string={"search": "Oat"})
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Oat Milk" in html
    assert "Dish Soap" not in html


def test_category_filter(client):
    add_test_item("Oat Milk", category="Food")
    add_test_item("Dish Soap", category="Cleaning")

    response = client.get("/", query_string={"category": "Food"})
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Oat Milk" in html
    assert "Dish Soap" not in html


def test_location_filter(client):
    add_test_item("Milk", location="Fridge")
    add_test_item("Rice", location="Pantry")

    response = client.get("/", query_string={"location": "Fridge"})
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Milk" in html
    assert "Rice" not in html


def test_sort_by_name(client):
    add_test_item("Zucchini")
    add_test_item("Apple")
    add_test_item("Banana")

    response = client.get("/", query_string={"sort": "name"})
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert html.index("Apple") < html.index("Banana")
    assert html.index("Banana") < html.index("Zucchini")
