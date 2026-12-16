from .models import Cart, Category


def get_or_create_cart(request):
    """Retrieve or create the active cart for an authenticated user or guest session."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        # Merge any existing guest session cart into the authenticated user's cart
        session_key = request.session.session_key
        if session_key:
            guest_cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
            if guest_cart and guest_cart.pk != cart.pk:
                for item in guest_cart.items.select_related("product"):
                    existing = cart.items.filter(product=item.product).first()
                    if existing:
                        max_qty = item.product.stock
                        existing.quantity = min(existing.quantity + item.quantity, max_qty) if max_qty > 0 else existing.quantity
                        existing.save()
                    elif item.product.stock > 0:
                        item.cart = cart
                        item.quantity = min(item.quantity, item.product.stock)
                        item.save()
                guest_cart.delete()
        return cart

    if not request.session.session_key:
        request.session.create()
    cart, _ = Cart.objects.get_or_create(
        session_key=request.session.session_key,
        user=None,
    )
    return cart


def store_context(request):
    """Inject global navigation categories and cart item count into all templates."""
    cart_count = 0
    try:
        if request.user.is_authenticated:
            cart = Cart.objects.filter(user=request.user).prefetch_related("items").first()
        elif request.session.session_key:
            cart = Cart.objects.filter(
                session_key=request.session.session_key, user__isnull=True
            ).prefetch_related("items").first()
        else:
            cart = None

        if cart:
            cart_count = cart.total_items
    except Exception:
        cart_count = 0

    try:
        nav_categories = list(Category.objects.all()[:8])
    except Exception:
        nav_categories = []

    return {
        "cart_item_count": cart_count,
        "nav_categories": nav_categories,
    }
