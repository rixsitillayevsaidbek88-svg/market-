"""
Products app views - Home, Category, Detail, Search, Favorites, Cart
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from django.http import JsonResponse
from asgiref.sync import async_to_sync
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.utils.translation import gettext_lazy as _

from .models import Category, Product, ProductImage, Favorite, Cart, CartItem
from .forms import SearchFilterForm
from promotions.models import Promotion


class AIChatView(View):
    """Return a Groq-powered answer for the website assistant."""

    def post(self, request):
        message = request.POST.get('message', '').strip()
        if not message:
            return JsonResponse({'error': "Savol yozing."}, status=400)
        if len(message) > 2000:
            return JsonResponse({'error': "Savol 2000 belgidan oshmasin."}, status=400)

        from telegram_bot.bot import ask_groq_ai
        answer = async_to_sync(ask_groq_ai)(message)
        return JsonResponse({'answer': answer})


# =============================================
# HOME PAGE
# =============================================

class HomeView(View):
    template_name = 'home.html'

    def get(self, request):
        from django.utils import timezone
        now = timezone.now()

        # Active promotions/banners
        banners = Promotion.objects.filter(
            is_active=True,
            start_date__lte=now,
            end_date__gte=now,
        ).order_by('order')

        # Featured products
        featured_products = Product.objects.filter(
            is_active=True, is_featured=True
        ).select_related('category')[:8]

        # New arrivals
        new_products = Product.objects.filter(
            is_active=True
        ).select_related('category').order_by('-created_at')[:12]

        # Best sellers
        best_sellers = Product.objects.filter(
            is_active=True
        ).select_related('category').order_by('-sold_count')[:12]

        # Discounted products
        discounted = Product.objects.filter(
            is_active=True, discount__gt=0
        ).select_related('category').order_by('-discount')[:12]

        # Categories
        categories = Category.objects.filter(is_active=True).order_by('order')

        # User favorites
        user_favorites = set()
        if request.user.is_authenticated:
            user_favorites = set(
                Favorite.objects.filter(user=request.user).values_list('product_id', flat=True)
            )

        context = {
            'banners': banners,
            'featured_products': featured_products,
            'new_products': new_products,
            'best_sellers': best_sellers,
            'discounted': discounted,
            'categories': categories,
            'user_favorites': user_favorites,
        }
        return render(request, self.template_name, context)


# =============================================
# PRODUCT LIST / SEARCH / FILTER
# =============================================

class ProductListView(View):
    template_name = 'products/list.html'

    def get(self, request):
        form = SearchFilterForm(request.GET)
        products = Product.objects.filter(is_active=True).select_related('category')

        if form.is_valid():
            q = form.cleaned_data.get('q')
            category = form.cleaned_data.get('category')
            price_min = form.cleaned_data.get('price_min')
            price_max = form.cleaned_data.get('price_max')
            has_discount = form.cleaned_data.get('has_discount')
            in_stock = form.cleaned_data.get('in_stock')
            min_rating = form.cleaned_data.get('min_rating')
            sort = form.cleaned_data.get('sort')

            if q:
                products = products.filter(
                    Q(name__icontains=q) |
                    Q(description__icontains=q) |
                    Q(category__name__icontains=q)
                )
            if category:
                products = products.filter(category=category)
            if price_min is not None:
                products = products.filter(price__gte=price_min)
            if price_max is not None:
                products = products.filter(price__lte=price_max)
            if has_discount:
                products = products.filter(discount__gt=0)
            if in_stock:
                products = products.filter(stock__gt=0)
            if min_rating:
                products = products.filter(rating__gte=min_rating)

            # Sorting
            sort_map = {
                'price_asc': 'price',
                'price_desc': '-price',
                'newest': '-created_at',
                'best_selling': '-sold_count',
                'top_rated': '-rating',
            }
            if sort and sort in sort_map:
                products = products.order_by(sort_map[sort])

        total_count = products.count()
        paginator = Paginator(products, 24)
        page_obj = paginator.get_page(request.GET.get('page'))

        categories = Category.objects.filter(is_active=True)

        user_favorites = set()
        if request.user.is_authenticated:
            user_favorites = set(
                Favorite.objects.filter(user=request.user).values_list('product_id', flat=True)
            )

        return render(request, self.template_name, {
            'form': form,
            'page_obj': page_obj,
            'total_count': total_count,
            'categories': categories,
            'user_favorites': user_favorites,
        })


# =============================================
# CATEGORY PAGE
# =============================================

class CategoryView(View):
    template_name = 'products/list.html'

    def get(self, request, slug):
        category = get_object_or_404(Category, slug=slug, is_active=True)
        products = Product.objects.filter(
            is_active=True, category=category
        ).select_related('category')

        # Apply same sort filters
        sort = request.GET.get('sort', '')
        sort_map = {
            'price_asc': 'price',
            'price_desc': '-price',
            'newest': '-created_at',
            'best_selling': '-sold_count',
            'top_rated': '-rating',
        }
        if sort in sort_map:
            products = products.order_by(sort_map[sort])

        total_count = products.count()
        paginator = Paginator(products, 24)
        page_obj = paginator.get_page(request.GET.get('page'))

        categories = Category.objects.filter(is_active=True)
        user_favorites = set()
        if request.user.is_authenticated:
            user_favorites = set(
                Favorite.objects.filter(user=request.user).values_list('product_id', flat=True)
            )

        return render(request, self.template_name, {
            'page_obj': page_obj,
            'total_count': total_count,
            'current_category': category,
            'categories': categories,
            'user_favorites': user_favorites,
            'form': SearchFilterForm(),
        })


# =============================================
# PRODUCT DETAIL
# =============================================

class ProductDetailView(View):
    template_name = 'products/detail.html'

    def get(self, request, slug):
        product = get_object_or_404(Product, slug=slug, is_active=True)
        extra_images = product.extra_images.all()

        # Related products
        related = Product.objects.filter(
            is_active=True, category=product.category
        ).exclude(pk=product.pk)[:8]

        is_favorite = False
        if request.user.is_authenticated:
            is_favorite = Favorite.objects.filter(
                user=request.user, product=product
            ).exists()

        # Cart item quantity for this product
        cart_qty = 0
        if request.user.is_authenticated:
            try:
                cart = request.user.cart
                cart_item = cart.items.filter(product=product).first()
                if cart_item:
                    cart_qty = cart_item.quantity
            except Exception:
                pass

        return render(request, self.template_name, {
            'product': product,
            'extra_images': extra_images,
            'related': related,
            'is_favorite': is_favorite,
            'cart_qty': cart_qty,
        })


# =============================================
# FAVORITES
# =============================================

@method_decorator(login_required, name='dispatch')
class FavoritesView(View):
    template_name = 'products/favorites.html'

    def get(self, request):
        if not request.user.is_approved:
            return redirect('users:pending')
        favorites = Favorite.objects.filter(
            user=request.user
        ).select_related('product__category').order_by('-created_at')
        return render(request, self.template_name, {'favorites': favorites})


class ToggleFavoriteView(View):
    def post(self, request, pk):
        if not request.user.is_authenticated:
            return JsonResponse({'status': 'login_required'}, status=401)
        if not request.user.is_approved:
            return JsonResponse({'status': 'not_approved'}, status=403)

        product = get_object_or_404(Product, pk=pk, is_active=True)
        fav, created = Favorite.objects.get_or_create(user=request.user, product=product)
        if not created:
            fav.delete()
            return JsonResponse({'status': 'removed', 'count': Favorite.objects.filter(user=request.user).count()})
        return JsonResponse({'status': 'added', 'count': Favorite.objects.filter(user=request.user).count()})


# =============================================
# CART
# =============================================

def get_or_create_cart(request):
    """Get cart for authenticated user or session-based cart."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    else:
        if not request.session.session_key:
            request.session.create()
        cart, _ = Cart.objects.get_or_create(
            session_key=request.session.session_key,
            user=None
        )
        return cart


class CartView(View):
    template_name = 'products/cart.html'

    def get(self, request):
        cart = get_or_create_cart(request)
        items = cart.items.select_related('product__category').all()
        return render(request, self.template_name, {
            'cart': cart,
            'items': items,
        })


class AddToCartView(View):
    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk, is_active=True)

        if not product.is_in_stock:
            return JsonResponse({'status': 'error', 'message': 'Mahsulot mavjud emas.'})

        cart = get_or_create_cart(request)
        cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)

        quantity = int(request.POST.get('quantity', 1))
        if not created:
            cart_item.quantity = min(cart_item.quantity + quantity, product.stock)
        else:
            cart_item.quantity = min(quantity, product.stock)
        cart_item.save()

        return JsonResponse({
            'status': 'ok',
            'message': f"'{product.name}' savatchaga qo'shildi.",
            'cart_count': cart.total_items,
            'item_qty': cart_item.quantity,
        })


class UpdateCartView(View):
    def post(self, request, item_id):
        cart = get_or_create_cart(request)
        item = get_object_or_404(CartItem, pk=item_id, cart=cart)
        quantity = int(request.POST.get('quantity', 1))

        if quantity < 1:
            item.delete()
            return JsonResponse({'status': 'removed', 'cart_count': cart.total_items})

        item.quantity = min(quantity, item.product.stock)
        item.save()
        return JsonResponse({
            'status': 'ok',
            'subtotal': float(item.subtotal),
            'cart_total': float(cart.total_price),
            'cart_count': cart.total_items,
        })


class RemoveFromCartView(View):
    def post(self, request, item_id):
        cart = get_or_create_cart(request)
        item = get_object_or_404(CartItem, pk=item_id, cart=cart)
        item.delete()
        return JsonResponse({
            'status': 'ok',
            'cart_total': float(cart.total_price),
            'cart_count': cart.total_items,
        })


class ClearCartView(View):
    def post(self, request):
        cart = get_or_create_cart(request)
        cart.items.all().delete()
        return JsonResponse({'status': 'ok'})


# =============================================
# SEARCH AUTOCOMPLETE (AJAX)
# =============================================

class SearchSuggestView(View):
    def get(self, request):
        q = request.GET.get('q', '').strip()
        if len(q) < 2:
            return JsonResponse({'results': []})
        products = Product.objects.filter(
            is_active=True,
            name__icontains=q
        ).values('id', 'name', 'price', 'image', 'slug')[:8]
        results = []
        for p in products:
            results.append({
                'id': p['id'],
                'name': p['name'],
                'price': f"{p['price']:,.0f} so'm",
                'url': f"/products/{p['slug']}/",
                'image': f"/media/{p['image']}" if p['image'] else '/static/images/no-image.svg',
            })
        return JsonResponse({'results': results})


# =============================================
# ERROR HANDLERS
# =============================================

def handler_404(request, exception):
    return render(request, '404.html', status=404)


def handler_500(request):
    return render(request, '500.html', status=500)
