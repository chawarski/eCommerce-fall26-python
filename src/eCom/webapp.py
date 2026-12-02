from flask import Flask, render_template, request
import pandas as pd
from sqlalchemy import create_engine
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
    
    if category:
        query += " AND category = %(cat)s"
        params["cat"] = category

    # If there is a search request, filter by search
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