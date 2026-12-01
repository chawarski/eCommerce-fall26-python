from . import database

#Initializes the database and populates it with inventory
#This is separate from the website startup to prevent
#unnecessarily rebuilding the database.

if __name__ == "__main__":

    if not database.createDB():
        raise SystemExit("Could not create database")

    if not database.createInventory():
        raise SystemExit("Could not load inventory")

    print("Database and inventory are ready.")