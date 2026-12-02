from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

# Purpose of Program:
# Overall, the purpose of the Product class is to store, manage, and
# validate product information while allowing it to interact with the
# SQL database. The class checks that product information is valid,
# determines whether a product is in stock, and calculates the total
# value of its inventory. The from_row method converts information
# retrieved from SQL into a Product object, while the to_sql method
# prepares product information to be inserted into the database.
# The image_path property converts binary image paths into readable
# strings so they can be used on the website. This allows us to reuse
# the Product class throughout the eCommerce application without
# having to repeatedly write the same code.

#Creates a class for storing product info
@dataclass
class Product:
    #Required product info
    category: str
    name: str
    price: Decimal
    quantity: int

    #Optional product info
    id: Optional[int] = None
    sku: Optional[str] = None
    description: Optional[str] = None
    image: Optional[bytes] = None

    #Runs when a product is created
    def __post_init__(self) -> None:
        if not self.category.strip():
            raise ValueError("Category cannot be empty")

        if not self.name.strip():
            raise ValueError("Product name cannot be empty")

        if self.price < Decimal("0.00"):
            raise ValueError("Price cannot be negative")

        if self.quantity < 0:
            raise ValueError("Quantity cannot be negative")

    #Determines whether a product is in stock
    @property
    def in_stock(self) -> bool:
        return self.quantity > 0

    #Calculates the total value of the inventory
    @property
    def inventory_value(self) -> Decimal:
        return self.price * self.quantity

    #Converts a row from MySQL into a Product object
    @classmethod
    def from_row(cls, row):
        return cls(**row)

    #Returns product values in the same order as the SQL INSERT statement
    def to_sql(self):
        return (self.category, self.name, self.sku, self.description,
                self.price, self.quantity, self.image)

    #The current CSV stores image paths in a binary column
    @property
    def image_path(self):
        if isinstance(self.image, bytes):
            return self.image.decode('utf-8', errors='ignore')
        return self.image