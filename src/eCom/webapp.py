
from decimal import Decimal, InvalidOperation
from pathlib import Path

from flask import Flask, flash, render_template, request, redirect, url_for, session
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from . import database
from sqlalchemy.engine import URL
import base64

#DB_NAME = "eCom_inventory"
#USER = "root"

app = Flask (__name__)
# Create a SQLAlchemy engine using the mysql+pymysql dialect
# CHANGED: Uses the local MySQL password from database.py
# instead of storing database credentials in multiple files.
engine = create_engine(
    URL.create(
        "mysql+pymysql",
        username=database.USER,
        password=database.get_password(),
        host="localhost",
        port=3306,
        database=database.DB_NAME
    )
)

@app.route("/")
def index():
    # Search
    search_query = request.args.get("query", "").strip()

    # Check if the sort by price switch is checked
    sort_by_price = "sort_price" in request.args

    # If there is Category filtering, using the nav buttons, filter by category
    category = request.args.get("category", "").strip()

    # Defualt to All
    params = {}
    query = """
        SELECT id, category, name, sku, description, price, quantity, image
        FROM products
        WHERE 1=1
    """

    # If there is a category request, add sql category line
    if category:
        query += " AND category = %(cat)s"
        params["cat"] = category

    # If there is a search request, add sql query lines
    if search_query:
        query += """
            AND (name LIKE %(search)s
                OR sku LIKE %(search)s
                OR description LIKE %(search)s)
        """
        params["search"] = f"%{search_query}%"
        
    df = pd.read_sql(query, con=engine, params=params)
    products = df.to_dict(orient="records")

    # Apply sorting if the checkbox was checked
    if sort_by_price:
        products = sorted(products, key=lambda item: item["price"])
    # For every item we need to convert from the blob format in DB to a usable image
    for item in products:
        image = item["image"]
        item["image"] = (
            "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")
            if image else None
        )
    return render_template("index.html", products=products, sort_by_price=sort_by_price, search_query=search_query, category=category)
    # add "Go to Cart" button

@app.route("/admin")
def admin():
    return _render_admin()


def _render_admin(new_product=None, status=200):
    query = """
        SELECT id, category, name, sku, description, price, quantity
        FROM products
    """
    df = pd.read_sql(query, con=engine)
    products = df.to_dict(orient="records")

    return render_template(
        "admin.html",
        products=products,
        new_product=new_product or {},
    ), status


@app.route("/admin/add", methods=["POST"])
def add_product():
    category = request.form.get("category", "").strip()
    name = request.form.get("name", "").strip()
    sku = request.form.get("sku", "").strip() or None
    description = request.form.get("description", "").strip() or None

    try:
        price = Decimal(request.form.get("price", ""))
        quantity = int(request.form.get("quantity", ""))
    except (InvalidOperation, ValueError):
        flash("Enter a valid price and whole-number quantity.", "danger")
        return _render_admin(request.form, 400)

    if not category or not name:
        flash("Category and product name are required.", "danger")
        return _render_admin(request.form, 400)
    if (
        len(category) > 50
        or len(name) > 50
        or (sku and len(sku) > 100)
        or (description and len(description.encode("utf-8")) > 65535)
    ):
        flash(
            "Category and name must be at most 50 characters, SKU at most 100, "
            "and description at most 65,535 bytes.",
            "danger",
        )
        return _render_admin(request.form, 400)
    if (
        not price.is_finite()
        or price < 0
        or price > Decimal("99999999.99")
        or price.as_tuple().exponent < -2
        or quantity < 0
        or quantity > 2147483647
    ):
        flash(
            "Price must be from 0 to 99,999,999.99 (up to 2 decimals) and "
            "quantity from 0 to 2,147,483,647.",
            "danger",
        )
        return _render_admin(request.form, 400)

    image = (
        Path(__file__).resolve().parent
        / "images"
        / "products"
        / "missing_image.jpg"
    ).read_bytes()

    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    INSERT INTO products
                        (category, name, sku, description, price, quantity, image)
                    VALUES
                        (:category, :name, :sku, :description, :price, :quantity, :image)
                """),
                {
                    "category": category,
                    "name": name,
                    "sku": sku,
                    "description": description,
                    "price": price,
                    "quantity": quantity,
                    "image": image,
                },
            )
    except IntegrityError:
        flash("That product name or SKU is already in use.", "danger")
        return _render_admin(request.form, 400)

    flash("Product added.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/update/<int:product_id>", methods=["POST"])
def update_product(product_id):
    category = request.form.get("category", "").strip()
    name = request.form.get("name", "").strip()
    sku = request.form.get("sku", "").strip() or None
    description = request.form.get("description", "").strip() or None

    try:
        price = Decimal(request.form.get("price", ""))
        quantity = int(request.form.get("quantity", ""))
    except (InvalidOperation, ValueError):
        flash("Enter a valid price and whole-number quantity.", "danger")
        return redirect(url_for("admin"))

    if not category or not name:
        flash("Category and product name are required.", "danger")
        return redirect(url_for("admin"))
    if not price.is_finite() or price < 0 or quantity < 0:
        flash("Price and quantity must be non-negative values.", "danger")
        return redirect(url_for("admin"))

    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    UPDATE products
                    SET category = :category,
                        name = :name,
                        sku = :sku,
                        description = :description,
                        price = :price,
                        quantity = :quantity
                    WHERE id = :id
                """),
                {
                    "category": category,
                    "name": name,
                    "sku": sku,
                    "description": description,
                    "price": price,
                    "quantity": quantity,
                    "id": product_id,
                },
            )
    except IntegrityError:
        flash("That product name or SKU is already in use.", "danger")
        return redirect(url_for("admin"))

    flash("Product updated.", "success")
    return redirect(url_for("admin"))


import base64
import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, session

# Make sure app.secret_key is set so Flask sessions work
app.secret_key = "cart-secret-key"


@app.route("/cart")
def cart():
    # Session stores cart as {"1": 2, "5": 1} (product_id: quantity)
    cart = session.get("cart", {})
    cart_items = []
    subtotal = 0.0

    if cart:
        product_ids = [int(pid) for pid in cart.keys()]
        placeholders = ", ".join([f"%(id_{i})s" for i in range(len(product_ids))])
        params = {f"id_{i}": pid for i, pid in enumerate(product_ids)}

        query = f"""
            SELECT id, name, sku, price, quantity, image
            FROM products
            WHERE id IN ({placeholders})
        """
        df = pd.read_sql(query, con=engine, params=params)

        for item in df.to_dict(orient="records"):
            pid_str = str(item["id"])
            cart_qty = cart.get(pid_str, 1)
            price = float(item["price"] or 0)
            item_subtotal = price * cart_qty
            subtotal += item_subtotal

            image = item["image"]
            item["image"] = (
                "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")
                if image else None
            )
            item["cart_qty"] = cart_qty
            item["subtotal"] = item_subtotal
            cart_items.append(item)

    tax = subtotal * 0.06
    total = subtotal + tax

    return render_template(
        "cart.html",
        cart_items=cart_items,
        subtotal=subtotal,
        tax=tax,
        total=total
    )


@app.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    cart = session.get("cart", {})
    pid_str = str(product_id)
    qty = int(request.form.get("quantity", 1))

    cart[pid_str] = cart.get(pid_str, 0) + qty
    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/cart/update/<int:product_id>", methods=["POST"])
def update_cart(product_id):
    cart = session.get("cart", {})
    pid_str = str(product_id)
    qty = int(request.form.get("quantity", 1))

    if qty > 0:
        cart[pid_str] = qty
    else:
        cart.pop(pid_str, None)

    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["POST"])
def checkout():
    cart = session.get("cart", {})
    product_ids = [int(pid) for pid in cart.keys()]

    if product_ids:
        # Build placeholders like: %(id_0)s, %(id_1)s, %(id_2)s, %(id_3)s
        placeholders = ", ".join([f"%(id_{i})s" for i in range(len(product_ids))])
        params = {f"id_{i}": pid for i, pid in enumerate(product_ids)}

        query = f"""
            SELECT id, category, name, sku, description, price, quantity
            FROM products
            WHERE id IN ({placeholders})
        """
        df = pd.read_sql(query, con=engine, params=params)

        # Ensure cart keys match the integer type of df["id"]
        cart_counts = {int(pid): int(qty) for pid, qty in cart.items()}

        # Map each row's 'id' to its count in the cart (defaulting to 0 if not in cart)
        df["quantity"] = df["quantity"] - df["id"].map(cart_counts).fillna(0).astype(int)

        # Optional: Prevent negative inventory
        df["quantity"] = df["quantity"].clip(lower=0)

        print(df)

        # Prepare the updated id and quantity pairs
        updates = [
            {"id": int(row["id"]), "quantity": int(row["quantity"])}
            for _, row in df.iterrows()
        ]

        if updates:
            # engine.begin() automatically commits the transaction when finished
            with engine.begin() as connection:
                connection.execute(
                    text("UPDATE products SET quantity = :quantity WHERE id = :id"),
                    updates
                )
        
    session.pop("cart", None)
    return redirect(url_for("index"))
# @app.route("/")
# def homepage():
#     return "Hello World!!"

# @app.route("/hello/<personName>")
# def hello(personName):
#     return f"<h1> HELLO {personName} </h1> <p> <h2> cool </h2>"

# @app.route("/helloPage/<personName>")
# def helloPage(personName):
#     return render_template("hello.html", personNameInTemplate = personName)

# app.run (debug=True)