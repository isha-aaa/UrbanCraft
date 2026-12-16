from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Cart, Category, Order, Payment, Product


class UrbanCartEndToEndTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username="admin_test",
            email="admin@test.com",
            password="AdminPassword123!",
        )
        self.customer = User.objects.create_user(
            username="shopper1",
            email="shopper1@test.com",
            password="ShopperPassword123!",
            first_name="Nadia",
            last_name="Karim",
        )
        self.cat_elec = Category.objects.create(name="Electronics", description="Tech gear")
        self.cat_fashion = Category.objects.create(name="Fashion", description="Apparel")

        self.prod_headphones = Product.objects.create(
            category=self.cat_elec,
            name="Studio Wireless Headphones",
            description="Crisp sound and long battery life.",
            price=Decimal("120.00"),
            stock=10,
            is_featured=True,
            is_active=True,
        )
        self.prod_shirt = Product.objects.create(
            category=self.cat_fashion,
            name="Classic Linen Shirt",
            description="Breathable summer shirt.",
            price=Decimal("45.00"),
            stock=3,
            is_featured=False,
            is_active=True,
        )

    def test_storefront_browse_search_and_category_filter(self):
        res_home = self.client.get(reverse("store:home"))
        self.assertEqual(res_home.status_code, 200)
        self.assertContains(res_home, "UrbanCart")

        res_search = self.client.get(reverse("store:product_list"), {"q": "Headphones"})
        self.assertEqual(res_search.status_code, 200)
        self.assertContains(res_search, "Studio Wireless Headphones")
        self.assertNotContains(res_search, "Classic Linen Shirt")

        res_cat = self.client.get(reverse("store:product_list"), {"category": self.cat_fashion.slug})
        self.assertEqual(res_cat.status_code, 200)
        self.assertContains(res_cat, "Classic Linen Shirt")
        self.assertNotContains(res_cat, "Studio Wireless Headphones")

        res_detail = self.client.get(reverse("store:product_detail", args=[self.prod_headphones.slug]))
        self.assertEqual(res_detail.status_code, 200)
        self.assertContains(res_detail, "120.00")

    def test_customer_registration_login_and_logout(self):
        res = self.client.post(
            reverse("store:register"),
            {
                "username": "newcustomer",
                "first_name": "Tariq",
                "last_name": "Hasan",
                "email": "tariq@example.com",
                "phone": "01711223344",
                "city": "Dhaka",
                "address": "Banani Road 11",
                "password1": "StrongPass2026!",
                "password2": "StrongPass2026!",
            },
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        new_user = User.objects.get(username="newcustomer")
        # Verify password is hashed (not stored plaintext)
        self.assertNotEqual(new_user.password, "StrongPass2026!")
        self.assertTrue(new_user.check_password("StrongPass2026!"))
        self.assertEqual(new_user.profile.phone, "01711223344")

        # Logout and login again
        res_out = self.client.post(reverse("store:logout"), follow=True)
        self.assertEqual(res_out.status_code, 200)

        res_in = self.client.post(
            reverse("store:login"),
            {"username": "newcustomer", "password": "StrongPass2026!"},
            follow=True,
        )
        self.assertEqual(res_in.status_code, 200)
        self.assertTrue(res_in.wsgi_request.user.is_authenticated)

    def test_cart_operations_and_checkout_flow(self):
        self.client.login(username="shopper1", password="ShopperPassword123!")

        # Add 2 headphones to cart
        self.client.post(
            reverse("store:add_to_cart", args=[self.prod_headphones.pk]),
            {"quantity": 2},
        )
        cart = Cart.objects.get(user=self.customer)
        self.assertEqual(cart.total_items, 2)
        item = cart.items.first()

        # Increment quantity to 3
        self.client.post(
            reverse("store:update_cart_item", args=[item.pk]),
            {"action": "increment"},
        )
        item.refresh_from_db()
        self.assertEqual(item.quantity, 3)

        # Checkout with bKash (recorded payment method & Pending status)
        res_checkout = self.client.post(
            reverse("store:checkout"),
            {
                "full_name": "Nadia Karim",
                "email": "shopper1@test.com",
                "phone": "01712345678",
                "shipping_address": "House 22, Road 5, Uttara",
                "city": "Dhaka",
                "postal_code": "1230",
                "payment_method": Payment.METHOD_BKASH,
                "transaction_reference": "TRX-998877",
                "notes": "Leave at reception",
            },
            follow=True,
        )
        self.assertEqual(res_checkout.status_code, 200)

        # Verify order, order item, payment record, stock deduction, and cleared cart
        order = Order.objects.get(user=self.customer)
        self.assertEqual(order.total_amount, Decimal("360.00"))  # Free shipping over $100
        self.assertEqual(order.status, Order.STATUS_PENDING)
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.payment.payment_method, Payment.METHOD_BKASH)
        self.assertEqual(order.payment.payment_status, Payment.STATUS_PENDING)
        self.assertEqual(order.payment.transaction_reference, "TRX-998877")

        self.prod_headphones.refresh_from_db()
        self.assertEqual(self.prod_headphones.stock, 7)
        self.assertEqual(cart.items.count(), 0)

        # Order history & detail views
        res_orders = self.client.get(reverse("store:order_list"))
        self.assertContains(res_orders, order.order_number)

    def test_admin_dashboard_access_and_management(self):
        # Regular customer cannot access admin dashboard
        self.client.login(username="shopper1", password="ShopperPassword123!")
        res_denied = self.client.get(reverse("store:admin_dashboard"))
        self.assertEqual(res_denied.status_code, 302)

        # Admin login & dashboard
        self.client.logout()
        self.client.post(
            reverse("store:admin_login"),
            {"username": "admin_test", "password": "AdminPassword123!"},
        )
        res_dash = self.client.get(reverse("store:admin_dashboard"))
        self.assertEqual(res_dash.status_code, 200)

        # Create category
        self.client.post(
            reverse("store:admin_category_create"),
            {"name": "Footwear", "description": "Shoes and sneakers", "icon": "shoe"},
        )
        cat_footwear = Category.objects.get(name="Footwear")

        # Create product
        self.client.post(
            reverse("store:admin_product_create"),
            {
                "name": "Trail Runner Pro",
                "category": cat_footwear.pk,
                "description": "All-terrain running shoe.",
                "price": "85.00",
                "stock": 15,
                "is_featured": True,
                "is_active": True,
            },
        )
        new_prod = Product.objects.get(name="Trail Runner Pro")

        # Update stock via stock manager
        self.client.post(
            reverse("store:admin_stock_update", args=[new_prod.pk]),
            {"stock": 42},
        )
        new_prod.refresh_from_db()
        self.assertEqual(new_prod.stock, 42)

        # Create an order and update its status & payment status from admin
        order = Order.objects.create(
            user=self.customer,
            full_name="Nadia Karim",
            email="shopper1@test.com",
            phone="01712345678",
            shipping_address="Uttara",
            city="Dhaka",
            total_amount=Decimal("85.00"),
        )
        Payment.objects.create(
            order=order,
            payment_method=Payment.METHOD_COD,
            payment_status=Payment.STATUS_PENDING,
            amount=Decimal("85.00"),
        )
        self.client.post(
            reverse("store:admin_order_detail", args=[order.pk]),
            {"status": Order.STATUS_SHIPPED, "payment_status": Payment.STATUS_PAID},
        )
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_SHIPPED)
        self.assertEqual(order.payment.payment_status, Payment.STATUS_PAID)

        # Toggle customer active status
        self.client.post(reverse("store:admin_customer_toggle", args=[self.customer.pk]))
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_active)

        # Delete product
        self.client.post(reverse("store:admin_product_delete", args=[new_prod.pk]))
        self.assertFalse(Product.objects.filter(pk=new_prod.pk).exists())
