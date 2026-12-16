# UrbanCart — E-commerce Website

**UrbanCart** is a complete, responsive e-commerce web application built with **HTML, CSS, JavaScript**, **Python Django**, and **MySQL (XAMPP)**.

---

## Features

### Customer Storefront
- **Authentication**: Customer registration, login, logout, and profile management with Django password hashing and CSRF protection.
- **Catalog & Discovery**: Responsive homepage, browse all products, search products by name, filter by category and stock availability, and sort by price or newest.
- **Product Details**: Product images, descriptions, prices, real-time stock status, quantity selector, and related products.
- **Shopping Cart**: Add items to cart (works for both guests and logged-in shoppers, with automatic merge on login), increment/decrement quantities, and remove items.
- **Checkout & Orders**: Validated shipping form, payment method selection (recorded without a live payment gateway), atomic stock validation and deduction, and customer order history with order status and payment details.

### Custom Admin Dashboard (`/dashboard/`)
- **Secure Staff Login**: Dedicated admin portal restricted to staff/superuser accounts.
- **Overview Dashboard**: Revenue, order, product, and customer KPIs, recent orders, and low-stock alerts.
- **Product Management**: Add, edit, and delete products with image uploads.
- **Category Management**: Create, update, and remove product categories.
- **Order Management**: View customer orders, filter by status, and update order status and payment status.
- **Customer Management**: View registered customer details, order counts, total spend, and activate/deactivate accounts.
- **Stock Manager**: Filter out-of-stock or low-stock products and update inventory counts inline.

---

## Database Models
- `User` (Django Auth) + `CustomerProfile`
- `Category`
- `Product`
- `Cart` & `CartItem`
- `Order` & `OrderItem`
- `Payment`

---

## Project Structure

```text
SWE Project/
├── manage.py
├── requirements.txt
├── setup_mysql.py           # Helper script to create urbancart_db in XAMPP MySQL
├── .env.example             # Environment variable template
├── urbancart/               # Django project settings & root URLs
│   ├── __init__.py          # PyMySQL MySQLdb compatibility shim
│   ├── settings.py
│   └── urls.py
├── store/                   # Main e-commerce application
│   ├── models.py
│   ├── forms.py
│   ├── views.py             # Customer views
│   ├── admin_views.py       # Custom admin dashboard views
│   ├── urls.py
│   ├── context_processors.py
│   ├── tests.py
│   └── management/commands/seed_data.py
├── templates/
│   ├── base.html
│   ├── store/               # Customer storefront templates
│   └── admin_dashboard/     # Custom admin dashboard templates
├── static/
│   ├── css/style.css
│   └── js/main.js
└── media/products/          # Product images
```

---

## Installation & Setup (Windows + VS Code + XAMPP)

### 1. Start MySQL in XAMPP
1. Open **XAMPP Control Panel**.
2. Click **Start** next to **MySQL** (port `3306`).

### 2. Configure Environment Variables
Copy `.env.example` to `.env` (already provided for local development) and verify your XAMPP MySQL credentials:

```env
DB_ENGINE=mysql
DB_NAME=urbancart_db
DB_USER=root
DB_PASSWORD=
DB_HOST=127.0.0.1
DB_PORT=3306
```

### 3. Activate Virtual Environment & Install Dependencies
Open the project folder in **VS Code** terminal (PowerShell):

```powershell
# Create virtual environment (if not already created)
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

### 4. Create the MySQL Database, Run Migrations & Seed Sample Data

```powershell
# Automatically create `urbancart_db` in XAMPP MySQL (or create it in phpMyAdmin)
python setup_mysql.py

# Apply Django migrations to MySQL
python manage.py migrate

# Seed 6 categories, 12 sample products with images, demo accounts, and sample orders
python manage.py seed_data
```

> **Note:** To run quickly without XAMPP MySQL (for testing), set `DB_ENGINE=sqlite` in `.env` and run `python manage.py migrate` and `python manage.py seed_data`.

### 5. Run the Development Server

```powershell
python manage.py runserver
```

Open your browser and visit:
- **Storefront**: `http://127.0.0.1:8000/`
- **Admin Dashboard**: `http://127.0.0.1:8000/dashboard/login/`
- **Django Built-in Admin**: `http://127.0.0.1:8000/django-admin/`

---

## Default Demo Accounts (Created by `seed_data`)

| Role | Username | Password | Login URL |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | `/dashboard/login/` |
| **Customer** | `customer` | `customer123` | `/login/` |

---

## Running Automated Tests

```powershell
$env:DB_ENGINE="sqlite"
python manage.py test store
```
