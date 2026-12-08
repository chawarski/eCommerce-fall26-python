import csv
import os
from pathlib import Path

import pymysql
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from .product import Product


#Setup mysql(or other) server on your system using the USER and PASSWORD.
#CHANGED: Each user can now use their own local MySQL password.

DB_NAME = "eCom_inventory"
USER = "root"

#Keep the password local instead of saving it in GitHub
def get_password():
    return os.environ["DB_PASSWORD"]


#Function to build local DB using python
def createDB() -> bool:

    #ADDED: Prevents errors when closing a failed connection
    connection = None

    try:
        connection = pymysql.connect(host='localhost', user=USER, password=get_password(), cursorclass=pymysql.cursors.DictCursor)
        with connection.cursor() as cursor:

            #CHANGED: Removed DROP DATABASE to prevent deletion
            #of existing products and inventory information.
            
            # Keep drop table for debug, comment out as needed
            # cursor.execute("DROP TABLE IF EXISTS products;")

            #Create the database (IF NOT EXISTS prevents errors if it already exists)
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")

            #Switch the active connection to the newly created database
            cursor.execute(f"USE `{DB_NAME}`;")

            #Create table using SQL
            sql = """
                CREATE TABLE IF NOT EXISTS products (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(50) UNIQUE,
                    category VARCHAR(50) NOT NULL,
                    price DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
                    quantity INT NOT NULL DEFAULT 0,
                    sku VARCHAR(100) UNIQUE,
                    description TEXT,
                    image MEDIUMBLOB
                );
            """
            cursor.execute(sql)
        connection.commit()

    except Exception as e:
        print(f"SQL Connection Error: {e}")
        return False

    #CHANGED: Only close the connection if one was established
    finally:
        if connection is not None:
            connection.close()

    return True


#Function to populate DB Table with data from a csv
#We are using a csv because we can create synthetic data in this format
def createInventory() -> bool:

    connection = None

    try:
        connection = pymysql.connect(host='localhost', user=USER, password=get_password(), cursorclass=pymysql.cursors.DictCursor)
        inventory_file = (Path(__file__).resolve().parent.parent / "inventory" / "electronics_shop_inventory.csv")

        #CHANGED: Use csv.reader to properly handle commas
        #Within product descriptions and skip empty rows.
        with inventory_file.open(encoding="utf-8", newline="") as file:
            reader = csv.reader(file)
            next(reader)
            row_data = [row for row in reader if row]

        with connection.cursor() as cursor:
            cursor.execute(f"USE `{DB_NAME}`;")
            #cursor.execute("TRUNCATE TABLE products;")  # need this for when there are changes made in product data
            sql = """
                INSERT INTO products (category, name, sku, description, price, quantity, image)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """

            for row in row_data:

                #ADDED: Check if a product already exists using
                #its SKU or name before inserting it into SQL.
                cursor.execute(
                    "SELECT id FROM products WHERE sku = %s OR name = %s",
                    (row[2], row[1])
                )

                #Skip existing products to preserve inventory
                if cursor.fetchone() is not None:
                    continue

                # Load image into MEDIUMBLOB column, defualting to missing image
                category_image = "missing_image.jpg"
                if row[0] == "GPUs":
                   category_image = "generic_gpu.jpg"
                if row[0] == "RAM":
                    category_image = "generic_RAM.jpg"
                if row[0] == "Cellphones":
                    category_image = "generic_phone.jpg"
                if row[0] == "Accessories":
                    category_image = "generic_accessories.jpg"
                    
                image_path = (Path(__file__).resolve().parent / "images" / "products" / category_image)                  
                with open(image_path, "rb") as image_file:
                    image_data = image_file.read()
                    row[6] = image_data
                
                cursor.execute(sql, row)
                print(f"Product inserted with ID: {cursor.lastrowid}")

                #Commit the transaction so the row is saved to the database
                connection.commit()

    except pymysql.IntegrityError as e:
        #Triggers if SKU or product name already exists
        print(f"Duplicate entry error: {e}")
        return False

    #ADDED: Handles other errors when loading inventory
    except Exception as e:
        print(f"Inventory Error: {e}")
        return False

    finally:
        if connection is not None:
            connection.close()

    return True


#Block to create a pandas object from the SQL DB
def getDFfromSQL() -> pd.DataFrame:
    #Create a SQLAlchemy engine using the mysql+pymysql dialect
    #Format: mysql+pymysql://username:password@host:port/database_name

    #CHANGED: Retrieve the local password and support passwords
    #containing special characters using URL.create.
    url = URL.create(
        "mysql+pymysql",
        username=USER,
        password=get_password(),
        host="localhost",
        port=3306,
        database=DB_NAME
    )

    engine = create_engine(url)

    #Read table or run a custom SQL query
    query = "SELECT id, category, name, sku, description, price, quantity, image FROM products"

    try:
        df = pd.read_sql(query, con=engine)
        #print(df.head())
        return df

    finally:
        engine.dispose()


# ---------------------------------------------------------
# ADDED: Product Class and SQL Integration
# ---------------------------------------------------------

# The purpose of the Product class and SQL integration is to allow
# information to be transferred between Python objects and the SQL
# database. The getProducts function retrieves information from SQL
# and uses the from_row method to create Product objects. The
# addProduct function uses the to_sql method to prepare and insert
# product information into the database. This allows us to use
# object-oriented programming throughout the application while
# maintaining the original database structure and functionality.

#Retrieves product information from SQL and converts it
#into individual Product objects.
def getProducts(category=None):

    connection = pymysql.connect(
        host='localhost',
        user=USER,
        password=get_password(),
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with connection.cursor() as cursor:

            sql = """
                SELECT id, category, name, sku, description,
                       price, quantity, image
                FROM products
            """

            # Allows products to be filtered by category
            if category:
                cursor.execute(
                    sql + " WHERE category = %s",
                    (category,)
                )
            else:
                cursor.execute(sql)

            rows = cursor.fetchall()

            # Create a list to store the Product objects
            products = []

            # Convert each SQL row into a Product object
            for row in rows:
                product = Product.from_row(row)
                products.append(product)

            return products

    finally:
        connection.close()


#Inserts information from a Product object into SQL
def addProduct(product: Product) -> int:

    # Check that the product is not already assigned a database ID
    if product.id is not None:
        raise ValueError("Product already has a database ID")

    # Validate product information before inserting into SQL
    product.__post_init__()

    connection = pymysql.connect(
        host='localhost',
        user=USER,
        password=get_password(),
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with connection.cursor() as cursor:

            sql = """
                INSERT INTO products (category, name, sku, description, price, quantity, image)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """

            #Convert the Product object into values SQL can accept
            cursor.execute(sql, product.to_sql())

            #Retrieve the ID automatically generated by SQL
            product_id = cursor.lastrowid

        #Save the product to the database
        connection.commit()

        #Assign the generated ID to the Product object
        product.id = product_id

        return product_id

    finally:
        connection.close()