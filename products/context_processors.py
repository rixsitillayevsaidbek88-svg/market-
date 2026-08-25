"""
Context processors - cart count, categories, site settings.
"""

from django.conf import settings


def cart_count(request):
    """Inject cart item count into every template."""
    count = 0
    try:
        if request.user.is_authenticated:
            from products.models import Cart
            cart = Cart.objects.filter(user=request.user).first()
            if cart:
                count = cart.total_items
        else:
            if request.session.session_key:
                from products.models import Cart
                cart = Cart.objects.filter(
                    session_key=request.session.session_key,
                    user=None
                ).first()
                if cart:
                    count = cart.total_items
    except Exception:
        pass
    return {'cart_count': count}


def categories_menu(request):
    """Inject active categories into every template."""
    try:
        from products.models import Category
        categories = Category.objects.filter(is_active=True).order_by('order')[:12]
    except Exception:
        categories = []
    return {'menu_categories': categories}


def site_settings(request):
    """Inject site-wide settings."""
    return {
        'SITE_NAME': getattr(settings, 'SITE_NAME', 'TechShop'),
        'SUPPORT_PHONE': getattr(settings, 'SUPPORT_PHONE', '+998994755750'),
        'SUPPORT_TELEGRAM': getattr(settings, 'SUPPORT_TELEGRAM', '@miga1kaa'),
    }
