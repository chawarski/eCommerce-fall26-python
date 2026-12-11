# eCommerce-fall26-python
Simple eCommerce project to demonstrate python usage for DSCI 6602 fall 2026
Create a eCommerce platform that simulates the sales of ELECTRONICS: phones, accessories, computers, etc


## Instructions
Build local SQL databse containing a starting inventory using \scr\python -m eCom.setup_database  (details below)
Run main application using \scr\python -m eCom

Catalog is at index.html with navigation options to cart.
Admin CRUD page where the inventory can be edited it at /admin. Need to manually enter the url.


## DB Design
| id | category | name | part_number | description | image | price | quantity |
| -- | -- | -- | --| -- | -- | -- | -- |
| 0 | GPU | nVidia RTX 5090 | G-RTX-5090 | GeForce RTX 5090 32GB GDDR7 PCI Express 5.0 ATX Graphics Card 32GD | img | $6500 | 10 |
| 1 | phone | Apple iPhone Duo | IP-DUO-256 | iPhone Duo 256GB Night Sky | img | $1999 | 10 |

## Database Setup Details

Install MySQL Server and make sure it is running locally. Install the required Python dependencies:

bash
pip install flask pymysql pandas sqlalchemy

Configure your local MySQL password using PowerShell:

powershell
$securePassword = Read-Host "MySQL password" -AsSecureString
$env:DB_PASSWORD = [System.Net.NetworkCredential]::new("", $securePassword).Password

The password must be configured whenever a new terminal is opened.

Initialize the database from the repository root:

bash
cd src
python -m eCom.setup_database

This creates the database and products table, imports inventory from the CSV, and prevents duplicate entries without deleting existing inventory.

Run the application:

bash
python -m eCom

Access the website at http://127.0.0.1:5000.
To run the Product class unit tests:

bash
python -m unittest test_product -v

Note: MySQL must be running on localhost using port 3306 and the root username.
