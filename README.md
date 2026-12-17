# Smart Household Inventory

Smart Household Inventory is a Flask web application for managing household items and a shopping list.

## Features

- User registration and login
- Add, edit and delete household items
- Organize items by category and location
- Track quantity and expiry dates
- Search and filter inventory
- Sort items by date, name, expiry date and quantity
- Display expiry warnings
- Add items to a shopping list
- Mark shopping items as purchased
- Edit and delete shopping list items
- Add purchased items back to the inventory
- Automatically combine identical inventory items with the same name, location and expiry date
- Flash messages for successful actions and errors

## Technologies

- Python
- Flask
- SQLite
- CS50 SQL
- Flask-Session
- Bootstrap 5
- Jinja2
- pytest

## Project Structure

```text
smart-household-inventory/
│
├── app.py
├── inventory.db
├── schema.sql
├── requirements.txt
├── README.md
│
├── static/
│   ├── style.css
│   └── script.js
│
├── templates/
│   ├── add_item.html
│   ├── edit_item.html
│   ├── index.html
│   ├── layout.html
│   ├── login.html
│   ├── register.html
│   ├── shopping.html
│   ├── shopping_add.html
│   └── shopping_edit.html
│
└── tests/
    ├── conftest.py
    └── test_flash_messages.py



## Testing

The application includes 69 automated tests written with pytest.

The test suite covers:

- User registration, login and logout.
- Authentication and session management.
- Inventory management: adding, editing and deleting items.
- Input validation and expiry date validation.
- Inventory search, filtering and sorting.
- Shopping list management.
- Moving shopping list items to inventory.
- User data isolation and access protection.
- Flash messages and error handling.

### Running tests

Activate the virtual environment:

```bash
source .venv/bin/activate
```

Run all tests:

```bash
python -m pytest -q
```

### Test coverage

To measure code coverage, run:

```bash
python -m pytest --cov=app --cov-branch --cov-report=term-missing
```

Latest test results:

- **69 tests passed**
- **99% code coverage for app.py**

Testing is performed using a separate SQLite test database (`test.db`), keeping the main application database (`inventory.db`) separate from test data.
