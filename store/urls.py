from django.urls import path
from . import admin_views, views

app_name = "store"

urlpatterns = [
    # Customer storefront
    path("", views.home, name="home"),
    path("products/", views.product_list, name="product_list"),
    path("products/<slug:slug>/", views.product_detail, name="product_detail"),

    # Shopping cart & checkout
    path("cart/", views.cart_view, name="cart"),
    path("cart/add/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path("cart/update/<int:item_id>/", views.update_cart_item, name="update_cart_item"),
    path("cart/remove/<int:item_id>/", views.remove_cart_item, name="remove_cart_item"),
    path("checkout/", views.checkout, name="checkout"),

    # Customer orders & authentication
    path("orders/", views.order_list, name="order_list"),
    path("orders/<str:order_number>/", views.order_detail, name="order_detail"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),

    # Custom Admin Dashboard
    path("dashboard/login/", admin_views.admin_login_view, name="admin_login"),
    path("dashboard/logout/", admin_views.admin_logout_view, name="admin_logout"),
    path("dashboard/", admin_views.admin_dashboard, name="admin_dashboard"),

    path("dashboard/products/", admin_views.admin_products, name="admin_products"),
    path("dashboard/products/add/", admin_views.admin_product_create, name="admin_product_create"),
    path("dashboard/products/<int:product_id>/edit/", admin_views.admin_product_edit, name="admin_product_edit"),
    path("dashboard/products/<int:product_id>/delete/", admin_views.admin_product_delete, name="admin_product_delete"),

    path("dashboard/categories/", admin_views.admin_categories, name="admin_categories"),
    path("dashboard/categories/add/", admin_views.admin_category_create, name="admin_category_create"),
    path("dashboard/categories/<int:category_id>/edit/", admin_views.admin_category_edit, name="admin_category_edit"),
    path("dashboard/categories/<int:category_id>/delete/", admin_views.admin_category_delete, name="admin_category_delete"),

    path("dashboard/orders/", admin_views.admin_orders, name="admin_orders"),
    path("dashboard/orders/<int:order_id>/", admin_views.admin_order_detail, name="admin_order_detail"),

    path("dashboard/customers/", admin_views.admin_customers, name="admin_customers"),
    path(
        "dashboard/customers/<int:user_id>/toggle/",
        admin_views.admin_customer_toggle_active,
        name="admin_customer_toggle",
    ),

    path("dashboard/stock/", admin_views.admin_stock, name="admin_stock"),
    path("dashboard/stock/<int:product_id>/update/", admin_views.admin_stock_update, name="admin_stock_update"),
]
