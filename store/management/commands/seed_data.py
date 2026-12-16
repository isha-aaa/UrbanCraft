from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from store.models import (
    Category,
    CustomerProfile,
    Order,
    OrderItem,
    Payment,
    Product,
)


def _load_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def generate_product_image(filename: str, title: str, category: str, bg_start: tuple, bg_end: tuple, accent: tuple, icon_type: str):
    """Generate a crisp 800x600 studio-style product card PNG in media/products/."""
    media_dir = Path(settings.MEDIA_ROOT) / "products"
    media_dir.mkdir(parents=True, exist_ok=True)
    out_path = media_dir / filename

    width, height = 800, 600
    img = Image.new("RGB", (width, height), bg_start)
    draw = ImageDraw.Draw(img)

    # Smooth vertical gradient
    for y in range(height):
        ratio = y / height
        r = int(bg_start[0] * (1 - ratio) + bg_end[0] * ratio)
        g = int(bg_start[1] * (1 - ratio) + bg_end[1] * ratio)
        b = int(bg_start[2] * (1 - ratio) + bg_end[2] * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Decorative soft circle behind product graphic
    draw.ellipse((230, 80, 570, 420), fill=(255, 255, 255))
    draw.ellipse((248, 98, 552, 402), outline=accent, width=4)

    # Draw clean geometric product silhouette
    cx, cy = 400, 245
    if icon_type == "headphones":
        draw.arc((cx - 95, cy - 90, cx + 95, cy + 80), 180, 360, fill=accent, width=16)
        draw.rounded_rectangle((cx - 110, cy - 10, cx - 68, cy + 75), radius=18, fill=(15, 23, 42))
        draw.rounded_rectangle((cx + 68, cy - 10, cx + 110, cy + 75), radius=18, fill=(15, 23, 42))
    elif icon_type == "watch":
        draw.rounded_rectangle((cx - 32, cy - 115, cx + 32, cy + 115), radius=12, fill=(51, 65, 85))
        draw.rounded_rectangle((cx - 65, cy - 65, cx + 65, cy + 65), radius=24, fill=(15, 23, 42), outline=accent, width=6)
        draw.line((cx, cy, cx, cy - 32), fill=(255, 255, 255), width=5)
        draw.line((cx, cy, cx + 26, cy + 10), fill=accent, width=5)
    elif icon_type == "keyboard":
        draw.rounded_rectangle((cx - 125, cy - 48, cx + 125, cy + 52), radius=14, fill=(15, 23, 42))
        for row in range(3):
            for col in range(8):
                kx = cx - 108 + col * 28
                ky = cy - 32 + row * 24
                draw.rounded_rectangle((kx, ky, kx + 20, ky + 16), radius=3, fill=accent if (row == 2 and col == 7) else (226, 232, 240))
    elif icon_type == "jacket":
        draw.polygon([(cx - 85, cy - 75), (cx - 35, cy - 95), (cx + 35, cy - 95), (cx + 85, cy - 75), (cx + 115, cy + 35), (cx + 72, cy + 50), (cx + 58, cy - 10), (cx + 58, cy + 90), (cx - 58, cy + 90), (cx - 58, cy - 10), (cx - 72, cy + 50), (cx - 115, cy + 35)], fill=accent)
        draw.line((cx, cy - 90, cx, cy + 90), fill=(15, 23, 42), width=4)
    elif icon_type == "shirt":
        draw.polygon([(cx - 95, cy - 55), (cx - 40, cy - 85), (cx + 40, cy - 85), (cx + 95, cy - 55), (cx + 75, cy - 10), (cx + 52, cy - 22), (cx + 52, cy + 88), (cx - 52, cy + 88), (cx - 52, cy - 22), (cx - 75, cy - 10)], fill=accent)
    elif icon_type == "shoe":
        draw.rounded_rectangle((cx - 115, cy + 25, cx + 115, cy + 62), radius=16, fill=(15, 23, 42))
        draw.polygon([(cx - 105, cy + 25), (cx - 70, cy - 45), (cx - 15, cy - 30), (cx + 35, cy - 10), (cx + 105, cy + 10), (cx + 105, cy + 28)], fill=accent)
        draw.line((cx - 40, cy - 15, cx + 20, cy + 5), fill=(255, 255, 255), width=6)
    elif icon_type == "lamp":
        draw.polygon([(cx - 70, cy - 10), (cx + 70, cy - 10), (cx + 45, cy - 85), (cx - 45, cy - 85)], fill=accent)
        draw.rectangle((cx - 8, cy - 10, cx + 8, cy + 75), fill=(15, 23, 42))
        draw.rounded_rectangle((cx - 55, cy + 70, cx + 55, cy + 90), radius=8, fill=(15, 23, 42))
    elif icon_type == "coffee":
        draw.rounded_rectangle((cx - 70, cy - 45, cx + 55, cy + 75), radius=18, fill=accent)
        draw.arc((cx + 35, cy - 25, cx + 95, cy + 45), 270, 90, fill=accent, width=14)
        draw.rounded_rectangle((cx - 82, cy + 75, cx + 68, cy + 92), radius=6, fill=(15, 23, 42))
    elif icon_type == "bag":
        draw.arc((cx - 45, cy - 105, cx + 45, cy - 25), 180, 360, fill=(15, 23, 42), width=12)
        draw.rounded_rectangle((cx - 82, cy - 60, cx + 82, cy + 88), radius=24, fill=accent)
        draw.rounded_rectangle((cx - 52, cy + 8, cx + 52, cy + 62), radius=12, fill=(15, 23, 42))
    elif icon_type == "sunglasses":
        draw.rounded_rectangle((cx - 115, cy - 28, cx - 18, cy + 36), radius=18, fill=(15, 23, 42), outline=accent, width=6)
        draw.rounded_rectangle((cx + 18, cy - 28, cx + 115, cy + 36), radius=18, fill=(15, 23, 42), outline=accent, width=6)
        draw.line((cx - 18, cy - 4, cx + 18, cy - 4), fill=accent, width=8)
    elif icon_type == "mat":
        draw.rounded_rectangle((cx - 110, cy - 42, cx + 90, cy + 42), radius=36, fill=accent)
        draw.ellipse((cx + 48, cy - 42, cx + 118, cy + 42), fill=(15, 23, 42), outline=(255, 255, 255), width=5)
        draw.ellipse((cx + 68, cy - 22, cx + 98, cy + 22), fill=accent)
    else:  # bottle
        draw.rounded_rectangle((cx - 32, cy - 105, cx + 32, cy - 75), radius=8, fill=(15, 23, 42))
        draw.rounded_rectangle((cx - 52, cy - 75, cx + 52, cy + 95), radius=24, fill=accent)
        draw.rectangle((cx - 52, cy - 10, cx + 52, cy + 20), fill=(15, 23, 42))

    # Category pill top-left
    cat_font = _load_font(18, bold=True)
    title_font = _load_font(28, bold=True)
    sub_font = _load_font(16, bold=False)

    draw.rounded_rectangle((36, 32, 240, 68), radius=18, fill=(15, 23, 42))
    draw.text((54, 40), category.upper()[:18], fill=(255, 255, 255), font=cat_font)

    # Bottom banner with product title
    draw.rectangle((0, 468, width, height), fill=(15, 23, 42))
    draw.text((40, 492), title[:38], fill=(255, 255, 255), font=title_font)
    draw.text((40, 536), "URBANCART CURATED COLLECTION", fill=(253, 186, 116), font=sub_font)

    img.save(out_path, format="PNG")
    return f"products/{filename}"


class Command(BaseCommand):
    help = "Seed UrbanCart with sample categories, products, images, users, and orders."

    def handle(self, *args, **options):
        self.stdout.write("Seeding UrbanCart sample data...")

        # 1. Admin & Customer Users
        admin_user, admin_created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@urbancart.local",
                "first_name": "UrbanCart",
                "last_name": "Admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if admin_created:
            admin_user.set_password("admin123")
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Created admin account: admin / admin123"))

        customer_user, cust_created = User.objects.get_or_create(
            username="customer",
            defaults={
                "email": "customer@urbancart.local",
                "first_name": "Ayesha",
                "last_name": "Rahman",
            },
        )
        if cust_created:
            customer_user.set_password("customer123")
            customer_user.save()
            profile, _ = CustomerProfile.objects.get_or_create(user=customer_user)
            profile.phone = "+880 1711-000123"
            profile.address = "House 14, Road 7, Dhanmondi"
            profile.city = "Dhaka"
            profile.postal_code = "1209"
            profile.save()
            self.stdout.write(self.style.SUCCESS("Created customer account: customer / customer123"))

        # 2. Categories
        category_specs = [
            ("Electronics", "Modern audio, wearables, and workspace tech.", "laptop"),
            ("Fashion", "Everyday outerwear and breathable essentials.", "shirt"),
            ("Footwear", "Cushioned sneakers and versatile urban shoes.", "shoe"),
            ("Home & Living", "Minimalist lighting and kitchen upgrades.", "home"),
            ("Accessories", "Travel backpacks, eyewear, and daily carry.", "watch"),
            ("Sports & Fitness", "Durable workout gear and hydration essentials.", "dumbbell"),
        ]
        categories = {}
        for name, desc, icon in category_specs:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={"description": desc, "icon": icon},
            )
            categories[name] = cat

        # 3. Sample Products with generated studio images
        product_specs = [
            {
                "name": "AeroPulse Wireless Headphones",
                "category": "Electronics",
                "price": Decimal("129.99"),
                "stock": 24,
                "is_featured": True,
                "description": "Active noise-cancelling over-ear headphones with 35-hour battery life, plush memory foam ear cushions, and USB-C fast charging.",
                "img": ("aeropulse-headphones.png", (239, 246, 255), (219, 234, 254), (37, 99, 235), "headphones"),
            },
            {
                "name": "ChronoFit Smart Watch Pro",
                "category": "Electronics",
                "price": Decimal("159.00"),
                "stock": 14,
                "is_featured": True,
                "description": "AMOLED fitness smartwatch with heart-rate tracking, sleep insights, 5ATM water resistance, and 10-day battery endurance.",
                "img": ("chronofit-watch.png", (241, 245, 249), (226, 232, 240), (234, 88, 12), "watch"),
            },
            {
                "name": "KeyCraft Mechanical Keyboard",
                "category": "Electronics",
                "price": Decimal("89.50"),
                "stock": 4,
                "is_featured": False,
                "description": "Compact 75% tactile mechanical keyboard with hot-swappable switches, aluminum frame, and warm white backlighting.",
                "img": ("keycraft-keyboard.png", (248, 250, 252), (226, 232, 240), (79, 70, 229), "keyboard"),
            },
            {
                "name": "MetroShield All-Weather Jacket",
                "category": "Fashion",
                "price": Decimal("94.00"),
                "stock": 18,
                "is_featured": True,
                "description": "Windproof and water-repellent commuter jacket crafted from breathable recycled nylon with zippered utility pockets.",
                "img": ("metroshield-jacket.png", (255, 247, 237), (254, 215, 170), (194, 65, 12), "jacket"),
            },
            {
                "name": "Essential Cotton Oxford Shirt",
                "category": "Fashion",
                "price": Decimal("44.99"),
                "stock": 32,
                "is_featured": False,
                "description": "Tailored 100% combed cotton Oxford shirt with a soft brushed finish designed for office days and weekend outings.",
                "img": ("cotton-oxford-shirt.png", (240, 253, 244), (187, 247, 208), (5, 150, 105), "shirt"),
            },
            {
                "name": "CloudStride Running Sneakers",
                "category": "Footwear",
                "price": Decimal("112.00"),
                "stock": 20,
                "is_featured": True,
                "description": "Lightweight knit runners featuring responsive dual-density cushioning and a high-grip rubber outsole for daily mileage.",
                "img": ("cloudstride-sneakers.png", (254, 242, 242), (254, 202, 202), (220, 38, 38), "shoe"),
            },
            {
                "name": "UrbanWalk Leather Loafers",
                "category": "Footwear",
                "price": Decimal("98.00"),
                "stock": 3,
                "is_featured": False,
                "description": "Hand-stitched full-grain leather slip-on loafers with cushioned insoles for effortless all-day comfort.",
                "img": ("urbanwalk-loafers.png", (255, 251, 235), (253, 230, 138), (180, 83, 9), "shoe"),
            },
            {
                "name": "NordicGlow Minimalist Desk Lamp",
                "category": "Home & Living",
                "price": Decimal("54.00"),
                "stock": 19,
                "is_featured": True,
                "description": "Adjustable matte-finish LED desk lamp with three color temperatures and eye-care diffused illumination.",
                "img": ("nordicglow-lamp.png", (255, 247, 237), (254, 215, 170), (234, 88, 12), "lamp"),
            },
            {
                "name": "Artisan Ceramic Pour-Over Set",
                "category": "Home & Living",
                "price": Decimal("38.50"),
                "stock": 25,
                "is_featured": False,
                "description": "Stoneware coffee dripper and matching carafe engineered for clean, balanced manual brewing at home.",
                "img": ("artisan-coffee-set.png", (245, 243, 255), (221, 214, 254), (109, 40, 217), "coffee"),
            },
            {
                "name": "Nomad 24L Laptop Backpack",
                "category": "Accessories",
                "price": Decimal("74.00"),
                "stock": 16,
                "is_featured": True,
                "description": "Water-resistant daily backpack with a padded 16-inch laptop sleeve, luggage pass-through strap, and hidden passport pocket.",
                "img": ("nomad-backpack.png", (236, 254, 255), (165, 243, 252), (8, 145, 178), "bag"),
            },
            {
                "name": "Solstice Polarized Sunglasses",
                "category": "Accessories",
                "price": Decimal("49.00"),
                "stock": 28,
                "is_featured": False,
                "description": "UV400 polarized lenses housed in lightweight acetate frames for crisp clarity on bright city afternoons.",
                "img": ("solstice-sunglasses.png", (254, 249, 195), (253, 224, 71), (202, 138, 4), "sunglasses"),
            },
            {
                "name": "FlexCore Non-Slip Yoga Mat",
                "category": "Sports & Fitness",
                "price": Decimal("36.00"),
                "stock": 22,
                "is_featured": False,
                "description": "6mm eco-TPE exercise mat with dual-sided grip texture, alignment guide lines, and included carrying strap.",
                "img": ("flexcore-yoga-mat.png", (236, 253, 245), (167, 243, 208), (16, 185, 129), "mat"),
            },
        ]

        created_products = []
        for spec in product_specs:
            filename, bg1, bg2, accent, icon = spec["img"]
            rel_img_path = generate_product_image(
                filename=filename,
                title=spec["name"],
                category=spec["category"],
                bg_start=bg1,
                bg_end=bg2,
                accent=accent,
                icon_type=icon,
            )
            product, _ = Product.objects.get_or_create(
                name=spec["name"],
                defaults={
                    "category": categories[spec["category"]],
                    "description": spec["description"],
                    "price": spec["price"],
                    "stock": spec["stock"],
                    "image": rel_img_path,
                    "is_featured": spec["is_featured"],
                    "is_active": True,
                },
            )
            if not product.image:
                product.image = rel_img_path
                product.save(update_fields=["image"])
            created_products.append(product)

        # 4. Sample Orders (only if no orders exist yet)
        if not Order.objects.exists() and len(created_products) >= 4:
            order1 = Order.objects.create(
                user=customer_user,
                full_name="Ayesha Rahman",
                email="customer@urbancart.local",
                phone="+880 1711-000123",
                shipping_address="House 14, Road 7, Dhanmondi",
                city="Dhaka",
                postal_code="1209",
                total_amount=created_products[0].price + created_products[7].price,
                status=Order.STATUS_DELIVERED,
                notes="Please call before delivery.",
            )
            OrderItem.objects.create(
                order=order1,
                product=created_products[0],
                product_name=created_products[0].name,
                unit_price=created_products[0].price,
                quantity=1,
            )
            OrderItem.objects.create(
                order=order1,
                product=created_products[7],
                product_name=created_products[7].name,
                unit_price=created_products[7].price,
                quantity=1,
            )
            Payment.objects.create(
                order=order1,
                payment_method=Payment.METHOD_BKASH,
                payment_status=Payment.STATUS_PAID,
                amount=order1.total_amount,
                transaction_reference="BKX9042817",
                paid_at=timezone.now(),
            )

            order2 = Order.objects.create(
                user=customer_user,
                full_name="Ayesha Rahman",
                email="customer@urbancart.local",
                phone="+880 1711-000123",
                shipping_address="House 14, Road 7, Dhanmondi",
                city="Dhaka",
                postal_code="1209",
                total_amount=created_products[5].price,
                status=Order.STATUS_PROCESSING,
            )
            OrderItem.objects.create(
                order=order2,
                product=created_products[5],
                product_name=created_products[5].name,
                unit_price=created_products[5].price,
                quantity=1,
            )
            Payment.objects.create(
                order=order2,
                payment_method=Payment.METHOD_COD,
                payment_status=Payment.STATUS_PENDING,
                amount=order2.total_amount,
            )
            self.stdout.write(self.style.SUCCESS("Created 2 sample orders with payment records."))

        self.stdout.write(
            self.style.SUCCESS(
                f"Done! {Category.objects.count()} categories and {Product.objects.count()} products ready."
            )
        )
