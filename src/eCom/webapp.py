from flask import Flask, render_template, request
import os
import pandas as pd
from sqlalchemy import create_engine

DB_NAME = "eCom_inventory"
USER = "root"
PASSWORD = "chargerhorse"

app = Flask (__name__)
# Create a SQLAlchemy engine using the mysql+pymysql dialect
# Format: mysql+pymysql://username:password@host:port/database_name
engine = create_engine(f"mysql+pymysql://{USER}:{PASSWORD}@localhost:3306/{DB_NAME}")
def clean_image(value):
    """Return just the filename, whether the DB gave bytes, a path, or nothing."""
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="ignore")
    if value is None or pd.isna(value) or not str(value).strip():
        return None
    return os.path.basename(str(value).strip())



@app.route("/")
def index():
    category = request.args.get("category")
    if category:
        query = "SELECT id, category, name, sku, description, image, price, quantity FROM products WHERE category = %(cat)s"
        df = pd.read_sql(query, con=engine, params={"cat": category})
    else:
        query = "SELECT id, category, name, sku, description, image, price, quantity FROM products"
        df = pd.read_sql(query, con=engine)

    products = df.to_dict(orient="records")
    for p in products:
        p["image"] = clean_image(p["image"])
    return render_template("index.html", products=products)
    # add "Go to Cart" button

@app.route("/cart")
def cart():
    # get shopping cart mini-DB and items in cart
    # Clicking on "add to cart" in catalog will add items to cart DB
    # cart needs buttons to change quantity/ delete items, responds to POST 
    #   return render_template("cart.html", products=items)
    return f"<h1> Create Shopping Cart </h1> <p> <h2> cool </h2>"

@app.route("/admin")
def admin():
    # display current inventory in verbose (editable) table
    # SCRUD capability: Search-Create-Read-Update-Delete
    # 
    #   return render_template("admin.html", products=products)
    return f"<h1> Create Inventory Management Page </h1> <p> <h2> cool </h2>"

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