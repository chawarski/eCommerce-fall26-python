from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

#Creates a Class for storing product information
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

    # Runs when a product is created
    def __post_init__(self) -> None:

        # Validates category
        if not self.category.strip():
            raise ValueError("Category cannot be empty")

        # Validates product name
        if not self.name.strip():
            raise ValueError("Product name cannot be empty")

        # Validates product price
        if self.price < Decimal("0.00"):
            raise ValueError("Price cannot be negative")

        # Validates product quantity
        if self.quantity < 0:
            raise ValueError("Quantity cannot be negative")

    # Determines whether a product is in stock
    @property
    def in_stock(self) -> bool:
        return self.quantity > 0

    # Calculates the total value of inventory
    @property
    def inventory_value(self) -> Decimal:
        return self.price * self.quantity

