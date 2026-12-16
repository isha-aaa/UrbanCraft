from functools import wraps
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import CategoryForm, OrderStatusForm, ProductForm, StyledLoginForm
from .models import Category, Order, Payment, Product


def staff_required(view_func):
    """Restrict access to authenticated staff or superuser accounts."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"/dashboard/login/?next={request.path}")
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, "Admin access is required to view this page.")
            return redirect("store:home")
        return view_func(request, *args, **kwargs)

    return _wrapped


def admin_login_view(request):
    """Dedicated secure login for UrbanCart administrators."""
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        return redirect("store:admin_dashboard")

    next_url = request.GET.get("next") or request.POST.get("next") or ""
    if request.method == "POST":
        form = StyledLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not (user.is_staff or user.is_superuser):
                messages.error(request, "This account does not have administrator privileges.")
            else:
                login(request, user)
                messages.success(request, f"Signed in as admin ({user.username}).")
                if next_url and next_url.startswith("/dashboard"):
                    return redirect(next_url)
                return redirect("store:admin_dashboard")
    else:
        form = StyledLoginForm(request)

    return render(request, "admin_dashboard/login.html", {"form": form, "next": next_url})


@require_POST
def admin_logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out of the admin dashboard.")
    return redirect("store:admin_login")


@staff_required
def admin_dashboard(request):
    """Main admin overview with store KPIs, recent orders, and low-stock alerts."""
    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    total_orders = Order.objects.count()
    total_customers = User.objects.filter(is_staff=False, is_superuser=False).count()

    revenue_data = (
        Order.objects.exclude(status=Order.STATUS_CANCELLED).aggregate(total=Sum("total_amount"))
    )
    total_revenue = revenue_data["total"] or 0

    pending_orders_count = Order.objects.filter(status=Order.STATUS_PENDING).count()
    low_stock_products = Product.objects.filter(stock__lte=5).select_related("category").order_by("stock")[:8]
    recent_orders = (
        Order.objects.select_related("user", "payment")
        .prefetch_related("items")
        .order_by("-created_at")[:8]
    )

    context = {
        "total_products": total_products,
        "total_categories": total_categories,
        "total_orders": total_orders,
        "total_customers": total_customers,
        "total_revenue": total_revenue,
        "pending_orders_count": pending_orders_count,
        "low_stock_products": low_stock_products,
        "recent_orders": recent_orders,
        "active_nav": "overview",
    }
    return render(request, "admin_dashboard/dashboard.html", context)


# --- Product Management ---


@staff_required
def admin_products(request):
    """List, search, and filter all products for admin management."""
    products = Product.objects.select_related("category").order_by("-created_at")
    categories = Category.objects.all()

    q = request.GET.get("q", "").strip()
    cat_id = request.GET.get("category", "").strip()

    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if cat_id.isdigit():
        products = products.filter(category_id=int(cat_id))

    return render(
        request,
        "admin_dashboard/products.html",
        {
            "products": products,
            "categories": categories,
            "query": q,
            "selected_category": cat_id,
            "active_nav": "products",
        },
    )


@staff_required
def admin_product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            messages.success(request, f"Product '{product.name}' created successfully.")
            return redirect("store:admin_products")
    else:
        form = ProductForm(initial={"is_active": True})

    return render(
        request,
        "admin_dashboard/product_form.html",
        {
            "form": form,
            "is_edit": False,
            "active_nav": "products",
        },
    )


@staff_required
def admin_product_edit(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            messages.success(request, f"Product '{product.name}' updated successfully.")
            return redirect("store:admin_products")
    else:
        form = ProductForm(instance=product)

    return render(
        request,
        "admin_dashboard/product_form.html",
        {
            "form": form,
            "product": product,
            "is_edit": True,
            "active_nav": "products",
        },
    )


@staff_required
@require_POST
def admin_product_delete(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    name = product.name
    product.delete()
    messages.info(request, f"Product '{name}' has been deleted.")
    return redirect("store:admin_products")


# --- Category Management ---


@staff_required
def admin_categories(request):
    categories = Category.objects.annotate(product_count=Count("products")).order_by("name")
    return render(
        request,
        "admin_dashboard/categories.html",
        {
            "categories": categories,
            "active_nav": "categories",
        },
    )


@staff_required
def admin_category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f"Category '{cat.name}' created successfully.")
            return redirect("store:admin_categories")
    else:
        form = CategoryForm()

    return render(
        request,
        "admin_dashboard/category_form.html",
        {
            "form": form,
            "is_edit": False,
            "active_nav": "categories",
        },
    )


@staff_required
def admin_category_edit(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            category = form.save()
            messages.success(request, f"Category '{category.name}' updated.")
            return redirect("store:admin_categories")
    else:
        form = CategoryForm(instance=category)

    return render(
        request,
        "admin_dashboard/category_form.html",
        {
            "form": form,
            "category": category,
            "is_edit": True,
            "active_nav": "categories",
        },
    )


@staff_required
@require_POST
def admin_category_delete(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    name = category.name
    category.delete()
    messages.info(request, f"Category '{name}' has been deleted.")
    return redirect("store:admin_categories")


# --- Order Management ---


@staff_required
def admin_orders(request):
    orders = Order.objects.select_related("user", "payment").prefetch_related("items").order_by("-created_at")
    status_filter = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()

    if status_filter:
        orders = orders.filter(status=status_filter)
    if q:
        orders = orders.filter(
            Q(order_number__icontains=q)
            | Q(full_name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
        )

    return render(
        request,
        "admin_dashboard/orders.html",
        {
            "orders": orders,
            "status_choices": Order.STATUS_CHOICES,
            "selected_status": status_filter,
            "query": q,
            "active_nav": "orders",
        },
    )


@staff_required
def admin_order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related("user", "payment").prefetch_related("items__product"),
        pk=order_id,
    )
    payment, _ = Payment.objects.get_or_create(
        order=order,
        defaults={
            "payment_method": Payment.METHOD_COD,
            "payment_status": Payment.STATUS_PENDING,
            "amount": order.total_amount,
        },
    )

    if request.method == "POST":
        form = OrderStatusForm(request.POST)
        if form.is_valid():
            new_status = form.cleaned_data["status"]
            new_payment_status = form.cleaned_data["payment_status"]

            order.status = new_status
            order.save(update_fields=["status", "updated_at"])

            payment.payment_status = new_payment_status
            if new_payment_status == Payment.STATUS_PAID and not payment.paid_at:
                payment.paid_at = timezone.now()
            payment.save(update_fields=["payment_status", "paid_at", "updated_at"])

            messages.success(
                request,
                f"Order {order.order_number} updated to '{order.status}' (Payment: {payment.payment_status}).",
            )
            return redirect("store:admin_order_detail", order_id=order.pk)
    else:
        form = OrderStatusForm(
            initial={
                "status": order.status,
                "payment_status": payment.payment_status,
            }
        )

    return render(
        request,
        "admin_dashboard/order_detail.html",
        {
            "order": order,
            "payment": payment,
            "form": form,
            "active_nav": "orders",
        },
    )


# --- Customer Management ---


@staff_required
def admin_customers(request):
    q = request.GET.get("q", "").strip()
    customers = (
        User.objects.filter(is_staff=False, is_superuser=False)
        .select_related("profile")
        .annotate(
            order_count=Count("orders"),
            total_spent=Sum("orders__total_amount"),
        )
        .order_by("-date_joined")
    )

    if q:
        customers = customers.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
            | Q(profile__phone__icontains=q)
        )

    return render(
        request,
        "admin_dashboard/customers.html",
        {
            "customers": customers,
            "query": q,
            "active_nav": "customers",
        },
    )


@staff_required
@require_POST
def admin_customer_toggle_active(request, user_id):
    customer = get_object_or_404(User, pk=user_id, is_staff=False, is_superuser=False)
    customer.is_active = not customer.is_active
    customer.save(update_fields=["is_active"])
    state = "activated" if customer.is_active else "deactivated"
    messages.info(request, f"Customer '{customer.username}' has been {state}.")
    return redirect("store:admin_customers")


# --- Stock Management ---


@staff_required
def admin_stock(request):
    filter_type = request.GET.get("filter", "all").strip()
    products = Product.objects.select_related("category").order_by("stock", "name")

    if filter_type == "out":
        products = products.filter(stock=0)
    elif filter_type == "low":
        products = products.filter(stock__gt=0, stock__lte=5)

    return render(
        request,
        "admin_dashboard/stock.html",
        {
            "products": products,
            "filter_type": filter_type,
            "active_nav": "stock",
        },
    )


@staff_required
@require_POST
def admin_stock_update(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    try:
        new_stock = int(request.POST.get("stock", product.stock))
        if new_stock < 0:
            raise ValueError("Stock cannot be negative")
    except (TypeError, ValueError):
        messages.error(request, "Please enter a valid non-negative stock quantity.")
        return redirect("store:admin_stock")

    product.stock = new_stock
    product.save(update_fields=["stock", "updated_at"])
    messages.success(request, f"Updated stock for '{product.name}' to {product.stock}.")
    return redirect(request.POST.get("next") or "store:admin_stock")
