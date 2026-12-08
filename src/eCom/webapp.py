
from decimal import Decimal, InvalidOperation
import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler

from flask import Flask, flash, render_template, request, redirect, url_for, session
from flask import send_from_directory
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from . import database
from sqlalchemy.engine import URL
import base64

#DB_NAME = "eCom_inventory"
#USER = "root"

app = Flask (__name__)

@app.route("/images/<path:filename>")
def product_images(filename):
    return send_from_directory("images", filename)

LOG_FILE = Path(__file__).resolve().parents[2] / "logs" / "product_deletions.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

deletion_logger = logging.getLogger("eCom.product_deletions")
deletion_logger.setLevel(logging.INFO)
deletion_logger.propagate = False
if not any(
    isinstance(handler, RotatingFileHandler)
    and Path(handler.baseFilename) == LOG_FILE
    for handler in deletion_logger.handlers
):
    log_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=1_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    log_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    )
    deletion_logger.addHandler(log_handler)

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
        WHERE quantity > 0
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

        if isinstance(image, bytes) and image.startswith(b"/images/"):
            item["image"] = image.decode("utf-8")
        elif isinstance(image, bytes):
            item["image"] = "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")
        else:
            item["image"] = image or "/images/products/missing_image.jpg"
    return render_template("index.html", products=products, sort_by_price=sort_by_price, search_query=search_query, category=category)
    # add "Go to Cart" button

@app.route("/admin")
def admin():
    return _render_admin()


# Reuse the page renderer on validation errors so the submitted values remain editable.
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
    # Keep these limits aligned with the products table's MySQL column definitions.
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

    # New rows need an image for the storefront, so use the bundled fallback.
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


@app.route("/admin/delete/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    reason = request.form.get("reason", "").strip()
    if not reason:
        flash("Provide a reason before deleting a product.", "danger")
        return redirect(url_for("admin"))
    if len(reason) > 500:
        flash("Deletion reason must be 500 characters or fewer.", "danger")
        return redirect(url_for("admin"))

    # Create this idempotently so existing databases need no destructive reseeding.
    with engine.begin() as connection:
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS product_deletion_log (
                log_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                product_id INT NOT NULL,
                category VARCHAR(50) NOT NULL,
                name VARCHAR(50),
                sku VARCHAR(100),
                price DECIMAL(10, 2) NOT NULL,
                quantity INT NOT NULL,
                reason VARCHAR(500) NOT NULL,
                deleted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """))

    with engine.begin() as connection:
        product = connection.execute(
            text("""
                SELECT id, category, name, sku, price, quantity
                FROM products
                WHERE id = :id
                FOR UPDATE
            """),
            {"id": product_id},
        ).mappings().first()

        if product is not None:
            connection.execute(
                text("""
                    INSERT INTO product_deletion_log
                        (product_id, category, name, sku, price, quantity, reason)
                    VALUES
                        (:id, :category, :name, :sku, :price, :quantity, :reason)
                """),
                {**product, "reason": reason},
            )
            connection.execute(
                text("DELETE FROM products WHERE id = :id"),
                {"id": product_id},
            )

    if product is None:
        flash("Product not found; nothing was deleted.", "warning")
    else:
        deletion_logger.info(
            "Deleted product id=%s category=%r name=%r sku=%r price=%s "
            "quantity=%s reason=%r",
            product["id"],
            product["category"],
            product["name"],
            product["sku"],
            product["price"],
            product["quantity"],
            reason,
        )
        flash("Product deleted and reason logged.", "success")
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
    try:
        qty = int(request.form.get("quantity", 1))
        if qty <= 0:
            raise ValueError
    except ValueError:
        flash("Please enter a valid positive quantity.", "danger")
        return redirect(url_for("cart"))

    cart[pid_str] = cart.get(pid_str, 0) + qty
    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/cart/update/<int:product_id>", methods=["POST"])
def update_cart(product_id):
    cart = session.get("cart", {})
    pid_str = str(product_id)
    try:
        qty = int(request.form.get("quantity", 1))
        if qty < 0:
            raise ValueError
    except ValueError:
        flash("Please enter a valid quantity.", "danger")
        return redirect(url_for("cart"))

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
    
        if len(df) != len(product_ids):
            flash("One or more products are no longer available.", "danger")
            return redirect(url_for("cart"))

        # Ensure cart keys match the integer type of df["id"]
        cart_counts = {int(pid): int(qty) for pid, qty in cart.items()}

        # Map each row's 'id' to its count in the cart (defaulting to 0 if not in cart)
        df["quantity"] = df["quantity"] - df["id"].map(cart_counts).fillna(0).astype(int)

        # Optional: Prevent negative inventory
        if (df["quantity"] < 0).any():
            flash("Insufficient stock to complete your purchase.", "danger")
            return redirect(url_for("cart"))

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
