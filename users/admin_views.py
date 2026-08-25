"""
Custom Admin Panel Views - Dashboard, User/Product/Order/Promotion management
"""

import json
import time
from datetime import timedelta
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Sum, Q
from django.utils import timezone
from django.core.paginator import Paginator

from .models import User, AdminAction, Notification
from telegram_bot.utils import notify_user_status_change


def admin_check(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


# =============================================
# ADMIN PANEL PASSWORD GATE (har 6 soatda so'raladi)
# =============================================

class AdminPanelUnlockView(View):
    template_name = 'admin_panel/unlock.html'

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        password = request.POST.get('password', '')
        correct_password = getattr(settings, 'ADMIN_PANEL_PASSWORD', 'davron123')
        if password == correct_password:
            request.session['admin_panel_unlocked_at'] = time.time()
            next_url = request.session.pop('admin_panel_next', None) or '/admin-panel/'
            return redirect(next_url)
        messages.error(request, "Parol noto'g'ri.")
        return render(request, self.template_name, {'error': True})


class AdminBaseView(View):
    """Base class: login va admin tekshiruvi."""
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f'/users/login/?next={request.path}')
        if not admin_check(request.user):
            messages.error(request, "Sizda admin huquqi yo'q.")
            return redirect('/')
        return super().dispatch(request, *args, **kwargs)

    def get_base_context(self):
        return {
            'pending_count': User.objects.filter(status=User.Status.PENDING).count(),
            'unread_count': Notification.objects.filter(is_read=False).count(),
        }


# =============================================
# DASHBOARD
# =============================================

class DashboardView(AdminBaseView):
    template_name = 'admin_panel/dashboard.html'

    def get(self, request):
        from orders.models import Order
        from products.models import Product

        now = timezone.now()
        today = now.date()

        stats = {
            'total_users': User.objects.filter(is_staff=False).count(),
            'pending_users': User.objects.filter(status=User.Status.PENDING).count(),
            'total_products': Product.objects.filter(is_active=True).count(),
            'total_orders': Order.objects.count(),
            'new_orders': Order.objects.filter(status=Order.Status.NEW).count(),
            'total_revenue': Order.objects.filter(
                status__in=[Order.Status.DELIVERED, Order.Status.CONFIRMED]
            ).aggregate(total=Sum('total_price'))['total'] or 0,
        }

        recent_orders = Order.objects.select_related('user').order_by('-created_at')[:10]
        recent_users = User.objects.filter(is_staff=False).order_by('-created_at')[:10]
        notifications = Notification.objects.filter(is_read=False).order_by('-created_at')[:20]

        # Daily orders - last 7 days
        daily_labels, daily_data = [], []
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            daily_labels.append(day.strftime('%d-%b'))
            daily_data.append(Order.objects.filter(created_at__date=day).count())

        # Monthly revenue - last 6 months
        monthly_labels, monthly_data = [], []
        for i in range(5, -1, -1):
            month_start = (now.replace(day=1) - timedelta(days=30 * i)).replace(day=1)
            month_end = (now.replace(day=1) - timedelta(days=30 * (i - 1))).replace(day=1) if i > 0 else now
            revenue = Order.objects.filter(
                created_at__gte=month_start,
                created_at__lt=month_end,
                status__in=[Order.Status.DELIVERED, Order.Status.CONFIRMED]
            ).aggregate(total=Sum('total_price'))['total'] or 0
            monthly_labels.append(month_start.strftime('%b %Y'))
            monthly_data.append(float(revenue))

        ctx = self.get_base_context()
        ctx.update({
            'stats': stats,
            'recent_orders': recent_orders,
            'recent_users': recent_users,
            'notifications': notifications,
            'daily_labels': json.dumps(daily_labels),
            'daily_data': json.dumps(daily_data),
            'monthly_labels': json.dumps(monthly_labels),
            'monthly_data': json.dumps(monthly_data),
        })
        return render(request, self.template_name, ctx)


# =============================================
# USER MANAGEMENT
# =============================================

class UserListView(AdminBaseView):
    template_name = 'admin_panel/users/list.html'

    def get(self, request):
        status_filter = request.GET.get('status', '')
        search = request.GET.get('q', '')
        users = User.objects.filter(is_staff=False).order_by('-created_at')
        if status_filter:
            users = users.filter(status=status_filter)
        if search:
            users = users.filter(
                Q(username__icontains=search) | Q(first_name__icontains=search) |
                Q(last_name__icontains=search) | Q(phone__icontains=search)
            )
        paginator = Paginator(users, 20)
        page = paginator.get_page(request.GET.get('page'))
        ctx = self.get_base_context()
        ctx.update({
            'page_obj': page,
            'status_filter': status_filter,
            'search': search,
            'status_choices': User.Status.choices,
        })
        return render(request, self.template_name, ctx)


class UserDetailView(AdminBaseView):
    template_name = 'admin_panel/users/detail.html'

    def get(self, request, pk):
        from orders.models import Order
        user = get_object_or_404(User, pk=pk)
        orders = Order.objects.filter(user=user).order_by('-created_at')
        actions = AdminAction.objects.filter(target_user=user).order_by('-created_at')
        ctx = self.get_base_context()
        ctx.update({'target_user': user, 'orders': orders, 'actions': actions})
        return render(request, self.template_name, ctx)


class UserActionView(AdminBaseView):
    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        action = request.POST.get('action')
        note = request.POST.get('note', '')
        status_map = {
            'approve': User.Status.APPROVED,
            'reject':  User.Status.REJECTED,
            'block':   User.Status.BLOCKED,
            'unblock': User.Status.APPROVED,
        }
        if action in status_map:
            user.status = status_map[action]
            user.save(update_fields=['status'])
            AdminAction.objects.create(admin=request.user, target_user=user, action=action, note=note)
            notify_user_status_change(user, action)
            msg_map = {
                'approve': f"{user.get_full_name()} tasdiqlandi.",
                'reject':  f"{user.get_full_name()} rad etildi.",
                'block':   f"{user.get_full_name()} bloklandi.",
                'unblock': f"{user.get_full_name()} bloki ochildi.",
            }
            messages.success(request, msg_map.get(action, 'Amal bajarildi.'))
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'ok', 'new_status': user.status})
        return redirect('admin_panel:user_list')


# =============================================
# PRODUCT MANAGEMENT
# =============================================

class AdminProductListView(AdminBaseView):
    template_name = 'admin_panel/products/list.html'

    def get(self, request):
        from products.models import Product, Category
        search = request.GET.get('q', '')
        category_id = request.GET.get('category', '')
        products = Product.objects.select_related('category').order_by('-created_at')
        if search:
            products = products.filter(name__icontains=search)
        if category_id:
            products = products.filter(category_id=category_id)
        paginator = Paginator(products, 20)
        page = paginator.get_page(request.GET.get('page'))
        ctx = self.get_base_context()
        ctx.update({
            'page_obj': page,
            'categories': Category.objects.filter(is_active=True),
            'search': search,
            'category_id': category_id,
        })
        return render(request, self.template_name, ctx)


class AdminProductAddView(AdminBaseView):
    template_name = 'admin_panel/products/form.html'

    def get(self, request):
        from products.forms import ProductForm
        ctx = self.get_base_context()
        ctx.update({'form': ProductForm(), 'action': 'add'})
        return render(request, self.template_name, ctx)

    def post(self, request):
        from products.forms import ProductForm
        from products.models import ProductImage
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            for img_file in request.FILES.getlist('extra_images'):
                ProductImage.objects.create(product=product, image=img_file)
            messages.success(request, f"'{product.name}' mahsuloti qo'shildi.")
            return redirect('admin_panel:product_list')
        ctx = self.get_base_context()
        ctx.update({'form': form, 'action': 'add'})
        return render(request, self.template_name, ctx)


class AdminProductEditView(AdminBaseView):
    template_name = 'admin_panel/products/form.html'

    def get(self, request, pk):
        from products.models import Product
        from products.forms import ProductForm
        product = get_object_or_404(Product, pk=pk)
        ctx = self.get_base_context()
        ctx.update({'form': ProductForm(instance=product), 'action': 'edit', 'product': product})
        return render(request, self.template_name, ctx)

    def post(self, request, pk):
        from products.models import Product, ProductImage
        from products.forms import ProductForm
        product = get_object_or_404(Product, pk=pk)
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            for img_file in request.FILES.getlist('extra_images'):
                ProductImage.objects.create(product=product, image=img_file)
            messages.success(request, f"'{product.name}' yangilandi.")
            return redirect('admin_panel:product_list')
        ctx = self.get_base_context()
        ctx.update({'form': form, 'action': 'edit', 'product': product})
        return render(request, self.template_name, ctx)


class AdminProductDeleteView(AdminBaseView):
    def post(self, request, pk):
        from products.models import Product
        product = get_object_or_404(Product, pk=pk)
        name = product.name
        product.delete()
        messages.success(request, f"'{name}' o'chirildi.")
        return redirect('admin_panel:product_list')


class AdminProductToggleView(AdminBaseView):
    def post(self, request, pk):
        from products.models import Product
        product = get_object_or_404(Product, pk=pk)
        product.is_active = not product.is_active
        product.save(update_fields=['is_active'])
        return JsonResponse({'status': 'ok', 'is_active': product.is_active})


# =============================================
# CATEGORY MANAGEMENT
# =============================================

class AdminCategoryListView(AdminBaseView):
    template_name = 'admin_panel/categories/list.html'

    def get(self, request):
        from products.models import Category
        categories = Category.objects.all().prefetch_related('products')
        ctx = self.get_base_context()
        ctx['categories'] = categories
        return render(request, self.template_name, ctx)


class AdminCategoryAddView(AdminBaseView):
    template_name = 'admin_panel/categories/form.html'

    def get(self, request):
        from products.forms import CategoryForm
        ctx = self.get_base_context()
        ctx.update({'form': CategoryForm(), 'action': 'add'})
        return render(request, self.template_name, ctx)

    def post(self, request):
        from products.forms import CategoryForm
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            category = form.save()
            messages.success(request, f"'{category.name}' kategoriyasi qo'shildi.")
            return redirect('admin_panel:category_list')
        ctx = self.get_base_context()
        ctx.update({'form': form, 'action': 'add'})
        return render(request, self.template_name, ctx)


class AdminCategoryEditView(AdminBaseView):
    template_name = 'admin_panel/categories/form.html'

    def get(self, request, pk):
        from products.forms import CategoryForm
        from products.models import Category
        category = get_object_or_404(Category, pk=pk)
        ctx = self.get_base_context()
        ctx.update({'form': CategoryForm(instance=category), 'action': 'edit', 'category': category})
        return render(request, self.template_name, ctx)

    def post(self, request, pk):
        from products.forms import CategoryForm
        from products.models import Category
        category = get_object_or_404(Category, pk=pk)
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            category = form.save()
            messages.success(request, f"'{category.name}' kategoriyasi yangilandi.")
            return redirect('admin_panel:category_list')
        ctx = self.get_base_context()
        ctx.update({'form': form, 'action': 'edit', 'category': category})
        return render(request, self.template_name, ctx)


class AdminCategoryDeleteView(AdminBaseView):
    def post(self, request, pk):
        from products.models import Category
        category = get_object_or_404(Category, pk=pk)
        name = category.name
        category.delete()
        messages.success(request, f"'{name}' kategoriyasi o'chirildi.")
        return redirect('admin_panel:category_list')


# =============================================
# ORDER MANAGEMENT
# =============================================

class AdminOrderListView(AdminBaseView):
    template_name = 'admin_panel/orders/list.html'

    def get(self, request):
        from orders.models import Order
        status_filter = request.GET.get('status', '')
        orders = Order.objects.select_related('user').order_by('-created_at')
        if status_filter:
            orders = orders.filter(status=status_filter)
        paginator = Paginator(orders, 20)
        page = paginator.get_page(request.GET.get('page'))
        ctx = self.get_base_context()
        ctx.update({
            'page_obj': page,
            'status_filter': status_filter,
            'status_choices': Order.Status.choices,
        })
        return render(request, self.template_name, ctx)


class AdminOrderDetailView(AdminBaseView):
    template_name = 'admin_panel/orders/detail.html'

    def get(self, request, pk):
        from orders.models import Order
        order = get_object_or_404(
            Order.objects.select_related('user').prefetch_related('items__product'), pk=pk
        )
        ctx = self.get_base_context()
        ctx.update({'order': order, 'status_choices': Order.Status.choices})
        return render(request, self.template_name, ctx)


class AdminOrderStatusView(AdminBaseView):
    def post(self, request, pk):
        from orders.models import Order
        order = get_object_or_404(Order, pk=pk)
        new_status = request.POST.get('status')
        if new_status in [s[0] for s in Order.Status.choices]:
            order.status = new_status
            order.save(update_fields=['status'])
            messages.success(request, f"Buyurtma #{order.id} holati: {order.get_status_display()}")
        return redirect('admin_panel:order_detail', pk=pk)


# =============================================
# PROMOTION MANAGEMENT
# =============================================

class AdminPromotionListView(AdminBaseView):
    template_name = 'admin_panel/promotions/list.html'

    def get(self, request):
        from promotions.models import Promotion
        ctx = self.get_base_context()
        ctx['promotions'] = Promotion.objects.order_by('-created_at')
        return render(request, self.template_name, ctx)


class AdminPromotionAddView(AdminBaseView):
    template_name = 'admin_panel/promotions/form.html'

    def get(self, request):
        from promotions.forms import PromotionForm
        ctx = self.get_base_context()
        ctx.update({'form': PromotionForm(), 'action': 'add'})
        return render(request, self.template_name, ctx)

    def post(self, request):
        from promotions.forms import PromotionForm
        form = PromotionForm(request.POST, request.FILES)
        if form.is_valid():
            promo = form.save()
            messages.success(request, f"'{promo.title}' aksiyasi yaratildi.")
            return redirect('admin_panel:promotion_list')
        ctx = self.get_base_context()
        ctx.update({'form': form, 'action': 'add'})
        return render(request, self.template_name, ctx)


class AdminPromotionEditView(AdminBaseView):
    template_name = 'admin_panel/promotions/form.html'

    def get(self, request, pk):
        from promotions.models import Promotion
        from promotions.forms import PromotionForm
        promo = get_object_or_404(Promotion, pk=pk)
        ctx = self.get_base_context()
        ctx.update({'form': PromotionForm(instance=promo), 'action': 'edit', 'promo': promo})
        return render(request, self.template_name, ctx)

    def post(self, request, pk):
        from promotions.models import Promotion
        from promotions.forms import PromotionForm
        promo = get_object_or_404(Promotion, pk=pk)
        form = PromotionForm(request.POST, request.FILES, instance=promo)
        if form.is_valid():
            promo = form.save()
            messages.success(request, f"'{promo.title}' aksiyasi yangilandi.")
            return redirect('admin_panel:promotion_list')
        ctx = self.get_base_context()
        ctx.update({'form': form, 'action': 'edit', 'promo': promo})
        return render(request, self.template_name, ctx)


class AdminPromotionDeleteView(AdminBaseView):
    def post(self, request, pk):
        from promotions.models import Promotion
        promo = get_object_or_404(Promotion, pk=pk)
        title = promo.title
        promo.delete()
        messages.success(request, f"'{title}' aksiyasi o'chirildi.")
        return redirect('admin_panel:promotion_list')


# =============================================
# NOTIFICATIONS API
# =============================================

class NotificationsView(AdminBaseView):
    def get(self, request):
        notifications = Notification.objects.filter(is_read=False).order_by('-created_at')[:10]
        data = [{
            'id': n.id, 'type': n.notification_type,
            'title': n.title, 'message': n.message,
            'link': n.link,
            'created_at': n.created_at.strftime('%d.%m.%Y %H:%M'),
        } for n in notifications]
        return JsonResponse({'notifications': data, 'count': len(data)})


class MarkNotificationsReadView(AdminBaseView):
    def post(self, request):
        Notification.objects.filter(is_read=False).update(is_read=True)
        return JsonResponse({'status': 'ok'})


# =============================================
# STATS API
# =============================================

class StatsAPIView(AdminBaseView):
    def get(self, request):
        from orders.models import Order
        from products.models import Product
        return JsonResponse({
            'total_users': User.objects.filter(is_staff=False).count(),
            'pending_users': User.objects.filter(status=User.Status.PENDING).count(),
            'total_products': Product.objects.filter(is_active=True).count(),
            'new_orders': Order.objects.filter(status=Order.Status.NEW).count(),
        })
