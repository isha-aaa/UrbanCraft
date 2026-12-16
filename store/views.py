from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .context_processors import get_or_create_cart
from .forms import (
    CheckoutForm,
    CustomerProfileForm,
    CustomerRegistrationForm,
    StyledLoginForm,
)
from .models import CartItem, Category, CustomerProfile, Order, OrderItem, Payment, Product


def home(request):
    """Storefront homepage with featured products, categories, and latest arrivals."""
    featured_products = (
        Product.objects.filter(is_active=True, is_featured=True)
        .select_related("category")[:8]
    )
    latest_products = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .order_by("-created_at")[:8]
    )
    categories = Category.objects.annotate(
        active_product_count=Count("products", filter=Q(products__is_active=True))
    ).order_by("name")

    context = {
        "featured_products": featured_products,
        "latest_products": latest_products,
        "categories": categories,
    }
    return render(request, "store/home.html", context)


def product_list(request):
    """Browse all active products with search by name, category filter, and sorting."""
    products_qs = Product.objects.filter(is_active=True).select_related("category")
    categories = Category.objects.annotate(
        active_product_count=Count("products", filter=Q(products__is_active=True))
    ).order_by("name")

    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    sort_by = request.GET.get("sort", "newest").strip()
    in_stock_only = request.GET.get("in_stock", "").strip() == "1"

    selected_category = None
    if category_slug:
        selected_category = Category.objects.filter(slug=category_slug).first()
        if selected_category:
            products_qs = products_qs.filter(category=selected_category)

    if query:
        products_qs = products_qs.filter(
            Q(name__icontains=query) | Q(description__icontains=query) | Q(category__name__icontains=query)
        )

    if in_stock_only:
        products_qs = products_qs.filter(stock__gt=0)

    sort_map = {
        "newest": "-created_at",
        "price_asc": "price",
        "price_desc": "-price",
        "name_asc": "name",
    }
    products_qs = products_qs.order_by(sort_map.get(sort_by, "-created_at"))

    paginator = Paginator(products_qs, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "categories": categories,
        "selected_category": selected_category,
        "query": query,
        "sort_by": sort_by,
        "in_stock_only": in_stock_only,
        "total_results": paginator.count,
    }
    return render(request, "store/product_list.html", context)


def product_detail(request, slug):
    """Detailed product page with image, price, stock, quantity selector, and related products."""
    product = get_object_or_404(
        Product.objects.select_related("category"),
        slug=slug,
        is_active=True,
    )
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(pk=product.pk)
        .select_related("category")[:4]
    )
    return render(
        request,
        "store/product_detail.html",
        {
            "product": product,
            "related_products": related_products,
        },
    )


def cart_view(request):
    """Display shopping cart with item quantities, totals, and checkout link."""
    cart = get_or_create_cart(request)
    items = cart.items.select_related("product", "product__category").all()
    subtotal = cart.subtotal
    shipping_fee = Decimal("0.00") if subtotal == 0 or subtotal >= Decimal("100.00") else Decimal("5.00")
    grand_total = subtotal + shipping_fee

    return render(
        request,
        "store/cart.html",
        {
            "cart": cart,
            "items": items,
            "subtotal": subtotal,
            "shipping_fee": shipping_fee,
            "grand_total": grand_total,
        },
    )


@require_POST
def add_to_cart(request, product_id):
    """Add a product (with requested quantity) to the active shopping cart."""
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "store:cart"

    if product.stock <= 0:
        messages.error(request, f"Sorry, '{product.name}' is currently out of stock.")
        return redirect(next_url)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        quantity = 1

    cart = get_or_create_cart(request)
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={"quantity": min(quantity, product.stock)},
    )

    if not created:
        new_qty = cart_item.quantity + quantity
        if new_qty > product.stock:
            cart_item.quantity = product.stock
            cart_item.save()
            messages.warning(
                request,
                f"Maximum available stock ({product.stock}) for '{product.name}' is now in your cart.",
            )
            return redirect(next_url)
        cart_item.quantity = new_qty
        cart_item.save()

    messages.success(request, f"Added {product.name} to your cart.")
    return redirect(next_url)


@require_POST
def update_cart_item(request, item_id):
    """Update quantity of a cart item or remove it if set to 0."""
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)

    action = request.POST.get("action")
    if action == "increment":
        new_qty = item.quantity + 1
    elif action == "decrement":
        new_qty = item.quantity - 1
    else:
        try:
            new_qty = int(request.POST.get("quantity", item.quantity))
        except (TypeError, ValueError):
            new_qty = item.quantity

    if new_qty <= 0:
        name = item.product.name
        item.delete()
        messages.info(request, f"Removed '{name}' from your cart.")
    elif new_qty > item.product.stock:
        item.quantity = max(1, item.product.stock)
        item.save()
        messages.warning(
            request,
            f"Only {item.product.stock} unit(s) of '{item.product.name}' are available.",
        )
    else:
        item.quantity = new_qty
        item.save()
        messages.success(request, f"Updated quantity for '{item.product.name}'.")

    return redirect("store:cart")


@require_POST
def remove_cart_item(request, item_id):
    """Remove an item from the shopping cart."""
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    name = item.product.name
    item.delete()
    messages.info(request, f"Removed '{name}' from your cart.")
    return redirect("store:cart")


@login_required
def checkout(request):
    """Place an order, deduct product stock atomically, and record payment method & status."""
    cart = get_or_create_cart(request)
    items = list(cart.items.select_related("product").all())

    if not items:
        messages.warning(request, "Your cart is empty. Add products before checking out.")
        return redirect("store:product_list")

    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    subtotal = cart.subtotal
    shipping_fee = Decimal("0.00") if subtotal >= Decimal("100.00") else Decimal("5.00")
    grand_total = subtotal + shipping_fee

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                # Re-validate stock with row locks to prevent overselling
                product_ids = [item.product_id for item in items]
                locked_products = {
                    p.pk: p for p in Product.objects.select_for_update().filter(pk__in=product_ids)
                }

                for item in items:
                    product = locked_products.get(item.product_id)
                    if not product or not product.is_active:
                        messages.error(request, f"'{item.product.name}' is no longer available.")
                        return redirect("store:cart")
                    if item.quantity > product.stock:
                        messages.error(
                            request,
                            f"Insufficient stock for '{product.name}'. Only {product.stock} left.",
                        )
                        return redirect("store:cart")

                # Recalculate authoritative total from locked product prices
                recalc_subtotal = sum(
                    locked_products[item.product_id].price * item.quantity for item in items
                )
                recalc_shipping = Decimal("0.00") if recalc_subtotal >= Decimal("100.00") else Decimal("5.00")
                recalc_total = recalc_subtotal + recalc_shipping

                order = Order.objects.create(
                    user=request.user,
                    full_name=form.cleaned_data["full_name"].strip(),
                    email=form.cleaned_data["email"].strip(),
                    phone=form.cleaned_data["phone"].strip(),
                    shipping_address=form.cleaned_data["shipping_address"].strip(),
                    city=form.cleaned_data["city"].strip(),
                    postal_code=form.cleaned_data.get("postal_code", "").strip(),
                    total_amount=recalc_total,
                    status=Order.STATUS_PENDING,
                    notes=form.cleaned_data.get("notes", "").strip(),
                )

                for item in items:
                    product = locked_products[item.product_id]
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        unit_price=product.price,
                        quantity=item.quantity,
                    )
                    product.stock -= item.quantity
                    product.save(update_fields=["stock", "updated_at"])

                payment_method = form.cleaned_data["payment_method"]
                trx_ref = form.cleaned_data.get("transaction_reference", "").strip()
                # No real payment gateway: record method and initial status only
                payment_status = Payment.STATUS_PENDING
                Payment.objects.create(
                    order=order,
                    payment_method=payment_method,
                    payment_status=payment_status,
                    amount=recalc_total,
                    transaction_reference=trx_ref,
                    paid_at=timezone.now() if payment_status == Payment.STATUS_PAID else None,
                )

                # Save latest shipping info to profile if empty
                if not profile.phone:
                    profile.phone = order.phone
                if not profile.address:
                    profile.address = order.shipping_address
                if not profile.city:
                    profile.city = order.city
                if not profile.postal_code:
                    profile.postal_code = order.postal_code
                profile.save()

                # Clear cart
                cart.items.all().delete()

            messages.success(
                request,
                f"Order {order.order_number} placed successfully! Thank you for shopping with UrbanCart.",
            )
            return redirect("store:order_detail", order_number=order.order_number)
    else:
        initial_name = request.user.get_full_name() or request.user.username
        form = CheckoutForm(
            initial={
                "full_name": initial_name,
                "email": request.user.email,
                "phone": profile.phone,
                "shipping_address": profile.address,
                "city": profile.city,
                "postal_code": profile.postal_code,
                "payment_method": Payment.METHOD_COD,
            }
        )

    return render(
        request,
        "store/checkout.html",
        {
            "form": form,
            "items": items,
            "subtotal": subtotal,
            "shipping_fee": shipping_fee,
            "grand_total": grand_total,
        },
    )


@login_required
def order_list(request):
    """Display the logged-in customer's previous orders and current statuses."""
    orders = (
        Order.objects.filter(user=request.user)
        .select_related("payment")
        .prefetch_related("items")
    )
    return render(request, "store/order_list.html", {"orders": orders})


@login_required
def order_detail(request, order_number):
    """Show full order summary, items, and recorded payment details."""
    order = get_object_or_404(
        Order.objects.select_related("payment").prefetch_related("items__product"),
        order_number=order_number,
        user=request.user,
    )
    return render(request, "store/order_detail.html", {"order": order})


def register_view(request):
    """Customer registration with password hashing and automatic login."""
    if request.user.is_authenticated:
        return redirect("store:home")

    if request.method == "POST":
        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            # Trigger guest cart merge if any items were added before registration
            get_or_create_cart(request)
            messages.success(request, f"Welcome to UrbanCart, {user.first_name or user.username}!")
            return redirect("store:home")
    else:
        form = CustomerRegistrationForm()

    return render(request, "store/register.html", {"form": form})


def login_view(request):
    """Customer login view."""
    if request.user.is_authenticated:
        return redirect("store:home")

    next_url = request.GET.get("next") or request.POST.get("next") or ""
    if request.method == "POST":
        form = StyledLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            get_or_create_cart(request)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            if user.is_staff or user.is_superuser:
                return redirect("store:admin_dashboard")
            return redirect("store:home")
    else:
        form = StyledLoginForm(request)

    return render(request, "store/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request):
    """Secure POST logout."""
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect("store:home")


@login_required
def profile_view(request):
    """Allow customers to view and update their contact and shipping info."""
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = CustomerProfileForm(request.POST, user=request.user)
        if form.is_valid():
            request.user.first_name = form.cleaned_data["first_name"].strip()
            request.user.last_name = form.cleaned_data["last_name"].strip()
            request.user.email = form.cleaned_data["email"]
            request.user.save(update_fields=["first_name", "last_name", "email"])

            profile.phone = form.cleaned_data.get("phone", "").strip()
            profile.address = form.cleaned_data.get("address", "").strip()
            profile.city = form.cleaned_data.get("city", "").strip()
            profile.postal_code = form.cleaned_data.get("postal_code", "").strip()
            profile.save()

            messages.success(request, "Your profile has been updated.")
            return redirect("store:profile")
    else:
        form = CustomerProfileForm(
            user=request.user,
            initial={
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
                "email": request.user.email,
                "phone": profile.phone,
                "address": profile.address,
                "city": profile.city,
                "postal_code": profile.postal_code,
            },
        )

    recent_orders = Order.objects.filter(user=request.user).select_related("payment")[:5]
    return render(
        request,
        "store/profile.html",
        {
            "form": form,
            "recent_orders": recent_orders,
        },
    )
