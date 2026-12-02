import unittest
from decimal import Decimal
from eCom.product import Product


#Tests the functionality of the Product class
class ProductTests(unittest.TestCase):

    #Tests whether a product is in stock
    def test_stock(self):
        product = Product("Phone", "iPhone", Decimal("999.99"), 10)

        self.assertTrue(product.in_stock)

        product.quantity = 0

        self.assertFalse(product.in_stock)

    #Tests the total value of product inventory
    def test_inventory_value(self):
        product = Product("Phone", "iPhone", Decimal("999.99"), 10)

        self.assertEqual(product.inventory_value, Decimal("9999.90"))

    #Tests converting an SQL row into a Product object
    def test_from_row(self):
        row = {
            "id": 1,
            "category": "Phone",
            "name": "iPhone",
            "price": Decimal("999.99"),
            "quantity": 10
        }

        product = Product.from_row(row)

        self.assertEqual(product.name, "iPhone")
        self.assertEqual(product.id, 1)

    #Tests converting Product information into SQL values
    def test_to_sql(self):
        product = Product("Phone", "iPhone", Decimal("999.99"), 10)

        self.assertEqual(
            product.to_sql(),
            ("Phone", "iPhone", None, None,
             Decimal("999.99"), 10, None)
        )

    #Tests whether negative prices are rejected
    def test_invalid_price(self):
        with self.assertRaises(ValueError):
            Product("Phone", "iPhone", Decimal("-10.00"), 10)


if __name__ == "__main__":
    unittest.main()