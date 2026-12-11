from .webapp import app
from . import database

# Main Application entry point
# to run this app, execute cd src and python -m eCom


def main() -> None:
    print("Hello from eCom")

    if False: # you only need to run this one time on your system to create DB, here for debug
        if database.createDB():
            print("Sucessfully created SQL database")

    if False: # you only need to run this one time to create table, or when we expand the inventory csv, here for debug
        if database.createInventory():
            print("Successfully populated database with products")


    app.run(debug=False)


if __name__ == "__main__":
    main()