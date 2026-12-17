import os

from cachelib.file import FileSystemCache
from cs50 import SQL
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_session import Session

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "cachelib"

session_dir = os.path.join(
    app.root_path,
    "instance",
    "sessions"
)

os.makedirs(session_dir, exist_ok=True)

app.config["SESSION_CACHELIB"] = FileSystemCache(
    cache_dir=session_dir,
    threshold=500
)

Session(app)

database_url = os.getenv(
    "DATABASE_URL",
    "sqlite:///inventory.db"
)

db = SQL(database_url)

@app.route("/")
def index():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user = db.execute(
        "SELECT username FROM users WHERE id = ?",
        session["user_id"]
    )

    if not user:
        session.clear()
        flash("Your session has expired. Please log in again.", "danger")
        return redirect(url_for("login"))

    search = request.args.get("search", "")

    category = request.args.get("category", "")

    location = request.args.get("location", "")

    sort = request.args.get("sort", "newest")

    query = """
    SELECT *
    FROM items
    WHERE user_id = ?
    """

    params = [session["user_id"]]

    order_by = "created_at DESC"

    if sort == "oldest":
        order_by = "created_at ASC"

    elif sort == "name":
         order_by = "name ASC"

    elif sort == "expiry":
        order_by = "expiry_date ASC"

    elif sort == "quantity":
        order_by = "quantity DESC"


    if search:
        query += " AND name LIKE ?"
        params.append(f"%{search}%")

    if category:
        query += " AND category = ?"
        params.append(category)

    if location:
        query += " AND location = ?"
        params.append(location)


    query += f" ORDER BY {order_by}"

    items = db.execute(query, *params)

    total_items = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM items
        WHERE user_id = ?
        """,
        session["user_id"]
    )[0]["total"]

    today = datetime.today().date()

    for item in items:

        if item["expiry_date"]:

            expiry = datetime.strptime(
                item["expiry_date"],
                "%Y-%m-%d"
            ).date()

            days_left = (expiry - today).days

            item["days_left"] = days_left

            if days_left < 0:
                item["status"] = "expired"

            elif days_left <= 3:
                item["status"] = "soon"

            else:
                item["status"] = "fresh"

        else:
            item["status"] = "none"

    expiring_items = 0
    expired_items = 0

    for item in items:

        if item.get("status") == "soon":
            expiring_items += 1

        elif item.get("status") == "expired":
            expired_items += 1

    shopping_count = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM shopping_list
        WHERE user_id = ?
        AND purchased = 0
        """,
        session["user_id"]
    )[0]["total"]

    return render_template(
        "index.html",
        username=user[0]["username"],
        items=items,
        total_items=total_items,
        search=search,
        category=category,
        location=location,
        expiring_items=expiring_items,
        expired_items=expired_items,
        sort=sort,
        shopping_count=shopping_count,

)


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET":
        return render_template("register.html")

    username = request.form.get("username")
    password = request.form.get("password")

    if not username:
        flash("Please enter a username", "danger")
        return redirect(url_for("register"))

    if not password:
        flash("Please enter a password", "danger")
        return redirect(url_for("register"))

    existing_user = db.execute(
        "SELECT * FROM users WHERE username = ?",
        username
    )

    if len(existing_user) != 0:
        flash("Username already exists.", "danger")
        return redirect(url_for("register"))

    password_hash = generate_password_hash(password)

    db.execute(
        "INSERT INTO users (username, hash) VALUES (?, ?)",
        username,
        password_hash
    )

    flash("Registration successful! Please log in.", "success")

    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username")
    password = request.form.get("password")

    if not username:
        flash("Please enter a username.", "danger")
        return redirect(url_for("login"))

    if not password:
        flash("Please enter a password.", "danger")
        return redirect(url_for("login"))

    users = db.execute(
        "SELECT * FROM users WHERE username = ?",
        username
    )

    if len(users) != 1:
        flash("Invalid username or password.", "danger")
        return redirect(url_for("login"))

    user = users[0]

    if not check_password_hash(user["hash"], password):
        flash("Invalid username or password.", "danger")
        return redirect(url_for("login"))

    session["user_id"] = user["id"]

    flash("Welcome back!", "success")

    return redirect(url_for("index"))

@app.route("/add", methods=["GET", "POST"])
def add():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "GET":
        return render_template("add_item.html")

    name = request.form.get("name")
    category = request.form.get("category")
    location = request.form.get("location")
    quantity = request.form.get("quantity")
    expiry_date = request.form.get("expiry_date")

    if not name:
        flash("Please enter an item name.", "danger")
        return redirect(url_for("add"))

    try:
        quantity = int(request.form.get("quantity"))
    except (TypeError, ValueError):
        flash("Please enter a valid quantity.", "danger")
        return redirect(url_for("add"))

    if quantity < 1:
        flash("Quantity muust be at least 1.", "danger")
        return redirect(url_for("add"))

    if not location:
        flash("Please select a location.", "danger")
        return redirect(url_for("add"))

    if expiry_date:
        try:
            expiry = datetime.strptime(
                expiry_date,
                "%Y-%m-%d"
            ).date()
        except ValueError:
            flash("Please enter a valid expiry date.", "danger")
            return redirect(url_for("add"))
        
        today = datetime.today().date()
        max_expiry = today + timedelta(days=3650)

        if expiry < today:
            flash("Expiry date cannot be in the past.", "danger")
            return redirect(url_for("add"))

        if expiry > max_expiry:
            flash("Expiry date cannot be more than 10 years in the feature.", "danger")
            return redirect(url_for("add"))

    db.execute(
        """
        INSERT INTO items
        (user_id, name, category, location, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        session["user_id"],
        name,
        category,
        location,
        quantity,
        expiry_date
    )

    return redirect(url_for("index"))

@app.route("/edit/<int:item_id>", methods=["GET", "POST"])
def edit(item_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "GET":

        item = db.execute(
            "SELECT * FROM items WHERE id = ? AND user_id = ?",
            item_id,
            session["user_id"]
        )

        if len(item) != 1:
            flash("Item not found", "danger")
            return redirect(url_for("index"))

        return render_template(
            "edit_item.html",
            item=item[0]
        )
    name = request.form.get("name")
    category = request.form.get("category")
    location = request.form.get("location")
    quantity = request.form.get("quantity")
    expiry_date = request.form.get("expiry_date")

    if not name:
        flash("Please enter an item.", "danger")
        return redirect(url_for("edit", item_id=item_id))

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        flash("Please enter a valid quantity.", "danger")
        return redirect(url_for("edit", item_id=item_id))

    if quantity < 1:
        flash("Quantity must be at least 1.", "danger")
        return redirect(url_for("edit", item_id=item_id))

    if not location:
        flash("Please select a location", "danger")
        return redirect(url_for("edit", item_id=item_id))

    if expiry_date:
        try:
            expiry = datetime.strptime(
                expiry_date,
                "%Y-%m-%d"
            ).date()
        except ValueError:
            flash("Please enter a valid expiry date.", "danger")
            return redirect(url_for("edit", item_id=item_id))

        today = datetime.today().date()
        max_expiry = today + timedelta(days=3650)

        if expiry < today:
            flash("Expiry date cannot be in the past.", "danger")
            return redirect(url_for("edit", item_id=item_id))

        if expiry > max_expiry:
            flash("Expiry date cannot be more than 10 years in the future.", "danger")
            return redirect(url_for("edit", item_id=item_id))

    db.execute(
        """
        UPDATE items
        SET name = ?,
            category = ?,
            location = ?,
            quantity = ?,
            expiry_date = ?
        WHERE id = ?
        AND user_id = ?
        """,
        name,
        category,
        location,
        quantity,
        expiry_date,
        item_id,
        session["user_id"]
    )

    flash("Item was updated.", "success")

    return redirect(url_for("index"))

@app.route("/delete/<int:item_id>", methods=["POST"])
def delete(item_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    item = db.execute(
        """
        SELECT id
        FROM items
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        session["user_id"]
    )

    if not item:
        flash("Shopping item not found.", "danger")
        return redirect(url_for("shopping"))

    db.execute(
        """
        DELETE FROM items
        WHERE id = ?
        AND user_id = ?
        """,
        item_id,
        session["user_id"]
    )

    flash("Item was removed from your list.", "success")

    return redirect(url_for("index"))

@app.route("/add_to_shopping/<int:item_id>")
def add_to_shopping(item_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    item = db.execute(
        """
        SELECT name, category
        FROM items
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        session["user_id"]
    )

    if not item:
        flash("Item not found.", "danger")
        return redirect(url_for("index"))

    db.execute(
        """
        INSERT INTO shopping_list
        (user_id, item_name, category)
        VALUES (?, ?, ?)
        """,
        session["user_id"],
        item[0]["name"],
        item[0]["category"]
    )

    flash(
        f"{item[0]['name']} was added to your shopping list.", "success"
          )

    return redirect(url_for("index"))

@app.route("/shopping-list")
def shopping():

    if "user_id" not in session:
        return redirect(url_for("login"))

    shopping_items = db.execute(
        """
        SELECT *
        FROM shopping_list
        WHERE user_id = ?
        ORDER BY created_at DESC
        """,
        session["user_id"]
    )

    return render_template(
        "shopping.html",
        shopping_items=shopping_items
    )

@app.route("/delete_shopping/<int:item_id>", methods=["POST"])
def delete_shopping(item_id):

    if "user_id" not in session:
            return redirect(url_for("login"))

    db.execute(
        """
        DELETE FROM shopping_list
        WHERE id = ?
        AND user_id = ?
        """,
        item_id,
        session["user_id"]
    )

    flash("Item was removed from your shopping list.", "success")

    return redirect(url_for("shopping"))

@app.route("/shopping/add", methods=["GET", "POST"])
def shopping_add():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        item_name = request.form.get("item_name")
        quantity = request.form.get("quantity")
        category = request.form.get("category")

        if not item_name:
            flash("Please enter an item name.", "danger")
            return redirect(url_for("shopping_add"))

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            flash("Please enter a valid quantity.", "danger")
            return redirect(url_for("shopping_add"))

        if quantity < 1:
            flash("Quantity must be at least 1.", "danger")
            return redirect(url_for("shopping_add"))

        db.execute("""
            INSERT INTO shopping_list
            (user_id, item_name, quantity, category)
            VALUES (?, ?, ?, ?)
        """,
        session["user_id"],
        item_name,
        quantity,
        category
        )

        flash("shopping item was added.", "success")

        return redirect(url_for("shopping"))

    return render_template("shopping_add.html")

@app.route("/edit-shopping/<int:item_id>", methods=["GET","POST"])
def edit_shopping(item_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "GET":

        item = db.execute(
            """
            SELECT *
            FROM shopping_list
            WHERE id = ? AND user_id = ?
            """,
            item_id,
            session["user_id"]
        )

        if not item:
            flash("Shopping item not found.", "danger")
            return redirect(url_for("shopping"))

        return render_template(
            "shopping_edit.html",
            item=item[0]
        )

    item_name = request.form.get("item_name")
    quantity = request.form.get("quantity")
    category = request.form.get("category")

    if not item_name:
        flash("Please enter an item name.", "danger")
        return redirect(url_for("edit_shopping", item_id=item_id))

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        flash("Please enter a valid quantity.", "danger")
        return redirect(url_for("edit_shopping", item_id=item_id))

    if quantity < 1:
        flash("Quantity must be at least 1.", "danger")
        return redirect(url_for("edit_shopping", item_id=item_id))


    db.execute(
        """
        UPDATE shopping_list
        SET item_name = ?,
            quantity = ?,
            category = ?
        WHERE id = ? AND user_id = ?
        """,
        item_name,
        quantity,
        category,
        item_id,
        session["user_id"]
    )

    flash("Shopping item was updated.", "success")

    return redirect(url_for("shopping"))

@app.route("/toggle-shopping/<int:item_id>", methods=["POST"])
def toggle_shopping(item_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    item = db.execute(
        """
        SELECT purchased
        FROM shopping_list
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        session["user_id"]
    )

    if not item:
        flash("Shopping item not found.", "danger")
        return redirect(url_for("shopping"))

    new_value = 0 if item[0]["purchased"] else 1

    db.execute(
        """
        UPDATE shopping_list
        SET purchased = ?
        WHERE id = ? AND user_id = ?
        """,
        new_value,
        item_id,
        session["user_id"]
    )

    return redirect("/shopping-list")

@app.route("/clear-purchased", methods=["POST"])
def clear_purchased():

    if "user_id" not in session:
        return redirect(url_for("login"))

    db.execute(
        """
        DELETE FROM shopping_list
        WHERE user_id = ?
        AND purchased = 1
        """,
        session["user_id"]
    )

    flash("Purchased items were removed from your shopping list.", "success")

    return redirect(url_for("shopping"))

@app.route("/add-to-inventory/<int:item_id>", methods=["POST"])
def add_to_inventory(item_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    location = request.form.get("location")
    expiry_date = request.form.get("expiry_date")

    if not location:
        flash("Please select a location.", "danger")
        return redirect(url_for("shopping"))

    if expiry_date:
        try:
            expiry = datetime.strptime(
                expiry_date,
                "%Y-%m-%d"
            ).date()
        except ValueError:
            flash("Please enter a valid expiry date.", "danger")
            return redirect(url_for("shopping"))

        today = datetime.today().date()
        max_expiry = today + timedelta(days=3650)

        if expiry < today:
            flash("Expiry date cannot be in the past.", "danger")
            return redirect(url_for("shopping"))

        if expiry > max_expiry:
            flash(
                "Expiry date cannot be more than 10 years in the future.",
             "danger"
            )
            return redirect(url_for("shopping"))

    item = db.execute(
        """
        SELECT item_name, category, quantity
        FROM shopping_list
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        session["user_id"]
    )

    if not item:
        flash("Shopping item not found.", "danger")
        return redirect(url_for("shopping"))

    quantity = item[0]["quantity"]

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        flash("Invalid quantity.", "danger")
        return redirect(url_for("shopping"))

    if quantity < 1:
        flash("Quantity must be at least 1.", "danger")
        return redirect(url_for("shopping"))


    existing_item = db.execute(
        """
        SELECT  id, quantity
        FROM items
        WHERE user_id = ?
        AND name = ?
        AND location = ?
        AND expiry_date = ?
        """,
        session["user_id"],
        item[0]["item_name"],
        location,
        expiry_date
    )

    if existing_item:

        db.execute(
            """
            UPDATE items
            SET quantity = quantity + ?
            WHERE id = ?
            AND user_id = ?
            """,
            item[0]["quantity"],
            existing_item[0]["id"],
            session["user_id"]
        )

    else:

     db.execute(
         """
            INSERT INTO items (user_id, name, category, location, quantity, expiry_date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            session["user_id"],
            item[0]["item_name"],
            item[0]["category"],
            location,
            item[0]["quantity"],
            expiry_date
     )

    db.execute(
        """
        DELETE FROM shopping_list
        WHERE id = ? AND user_id = ?
        """,
        item_id,
        session["user_id"]
    )

    flash(
        f"{item[0]['item_name']} was added to your inventory.",
        "success"
    )

    return redirect(url_for("shopping"))

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)