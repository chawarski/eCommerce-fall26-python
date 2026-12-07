from . import database
import os
from dotenv import load_dotenv
#only need to use if you cannot add vaiable to the .venv activation file
#Initializes the database and populates it with inventory
#This is separate from the website startup to prevent
#unnecessarily rebuilding the database.

if __name__ == "__main__":
    load_dotenv()
    DB_PASSWORD = os.getenv("DB_PASSSWORD")
    if not database.createDB():
        raise SystemExit("Could not create database")

    if not database.createInventory():
        raise SystemExit("Could not load inventory")

    print("Database and inventory are ready.")