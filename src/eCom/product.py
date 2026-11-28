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

#Runs when product is created
    def __post_init__(self) -> None:
        pass

#Not Done Yet Currently Still Working on it