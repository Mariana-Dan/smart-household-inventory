from app import db

def test_delete_shopping_flash(client):

    item_id = db.execute(
        """
        INSERT INTO shopping_list
        (user_id, item_name, category, quantity, purchased)
        VALUES (?, ?, ?, ?, ?)
        """,
        1,
        "Milk",
        "Food",
        2,
        0
    )

    response = client.post(
        f"/delete_shopping/{item_id}",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Item was removed from your shopping list." in response.data

def test_edit_shopping_flash(client):

    response = client.post(
        "/edit-shopping/1",
        data={
            "item_name": "Milk",
            "quantity": "3",
            "category": "Food"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Shopping item was updated." in response.data

def test_add_to_inventory_not_found_flask(client):

    response = client.post(
        "/add-to-inventory/999999",
        data={
            "location": "Kitchen",
            "expiry_date": ""
            },
        follow_redirects=True
        )

    assert response.status_code == 200
    assert b"Shopping item not found." in response.data

def test_clear_purchased_flask(client):

    response = client.post(
        "/clear-purchased",
        follow_redirects=True
    )
    assert response.status_code == 200
    assert b"Purchased items were removed from your shopping list." in response.data