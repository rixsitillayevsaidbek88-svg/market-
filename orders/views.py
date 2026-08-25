"""
Orders app views - Checkout, Order list, Order detail
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from django.contrib import messages
from django.http import JsonResponse
from django.utils.translation import gettext_lazy as _

from .models import Order, OrderItem
from .forms import CheckoutForm
from products.views import get_or_create_cart
from users.models import Notification
from telegram_bot.utils import notify_new_order


@method_decorator(login_required, name='dispatch')
class CheckoutView(View):
    template_name = 'orders/checkout.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_approved:
            return redirect('users:pending')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        cart = get_or_create_cart(request)
        if not cart.items.exists():
            messages.warning(request, _("Savatcha bo'sh. Avval mahsulot qo'shing."))
            return redirect('products:cart')

        # Pre-fill form with user data
        initial = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'phone': request.user.phone,
        }
        form = CheckoutForm(initial=initial)
        items = cart.items.select_related('product').all()
        return render(request, self.template_name, {
            'form': form,
            'cart': cart,
            'items': items,
        })

    def post(self, request):
        cart = get_or_create_cart(request)
        if not cart.items.exists():
            return redirect('products:cart')

        form = CheckoutForm(request.POST)
        items = cart.items.select_related('product').all()

        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.total_price = cart.total_price
            order.save()

            # Create order items & update stock/sold_count
            for cart_item in items:
                OrderItem.objects.create(
                    order=order,
                    product=cart_item.product,
                    product_name=cart_item.product.name,
                    product_image=cart_item.product.image.url if cart_item.product.image else '',
                    price=cart_item.product.price,
                    quantity=cart_item.quantity,
                )
                # Reduce stock, increase sold count
                product = cart_item.product
                product.stock = max(0, product.stock - cart_item.quantity)
                product.sold_count += cart_item.quantity
                product.save(update_fields=['stock', 'sold_count'])

            # Clear cart
            cart.items.all().delete()

            # Admin notification
            Notification.create_for_admins(
                notification_type=Notification.Type.NEW_ORDER,
                title=f"Yangi buyurtma #{order.id}",
                message=f"{order.get_full_name()} dan {order.total_price:,.0f} so'm buyurtma.",
                link=f"/admin-panel/orders/{order.id}/",
            )

            # Telegram notification
            notify_new_order(order)

            messages.success(
                request,
                _(f"Buyurtmangiz #{order.id} qabul qilindi! Tez orada siz bilan bog'lanamiz.")
            )
            return redirect('orders:detail', pk=order.id)

        return render(request, self.template_name, {
            'form': form,
            'cart': cart,
            'items': items,
        })


@method_decorator(login_required, name='dispatch')
class OrderListView(View):
    template_name = 'orders/list.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_approved:
            return redirect('users:pending')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        orders = Order.objects.filter(user=request.user).prefetch_related('items').order_by('-created_at')
        return render(request, self.template_name, {'orders': orders})


@method_decorator(login_required, name='dispatch')
class OrderDetailView(View):
    template_name = 'orders/detail.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_approved:
            return redirect('users:pending')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, pk):
        order = get_object_or_404(
            Order.objects.prefetch_related('items__product'),
            pk=pk, user=request.user
        )
        return render(request, self.template_name, {'order': order})


@method_decorator(login_required, name='dispatch')
class CancelOrderView(View):
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk, user=request.user)
        if order.status in [Order.Status.NEW, Order.Status.CONFIRMED]:
            order.status = Order.Status.CANCELLED
            order.save(update_fields=['status'])
            # Restore stock
            for item in order.items.all():
                if item.product:
                    item.product.stock += item.quantity
                    item.product.sold_count = max(0, item.product.sold_count - item.quantity)
                    item.product.save(update_fields=['stock', 'sold_count'])
            messages.success(request, _(f"Buyurtma #{order.id} bekor qilindi."))
        else:
            messages.error(request, _("Bu buyurtmani bekor qilib bo'lmaydi."))
        return redirect('orders:list')
