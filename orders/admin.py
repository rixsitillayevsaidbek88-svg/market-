"""
Orders app Django admin configuration.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'price', 'quantity', 'subtotal']
    fields = ['product', 'product_name', 'price', 'quantity', 'subtotal']

    def subtotal(self, obj):
        return f"{obj.subtotal:,.0f} so'm"
    subtotal.short_description = "Jami"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'get_full_name', 'phone', 'status_badge',
        'total_price_display', 'created_at'
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['first_name', 'last_name', 'phone', 'address']
    readonly_fields = ['created_at', 'updated_at', 'total_price']
    inlines = [OrderItemInline]
    list_per_page = 30

    fieldsets = (
        ('Mijoz', {'fields': ('user', 'first_name', 'last_name', 'phone')}),
        ('Manzil', {'fields': ('address', 'note')}),
        ('Holat', {'fields': ('status', 'total_price')}),
        ('Sanalar', {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['mark_confirmed', 'mark_delivered', 'mark_cancelled']

    def status_badge(self, obj):
        colors = {
            'new': '#0d6efd',
            'confirmed': '#0dcaf0',
            'preparing': '#ffc107',
            'shipped': '#6c757d',
            'delivered': '#198754',
            'cancelled': '#dc3545',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;border-radius:4px;font-size:12px">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Holat'

    def total_price_display(self, obj):
        return f"{obj.total_price:,.0f} so'm"
    total_price_display.short_description = "Summa"

    def mark_confirmed(self, request, queryset):
        queryset.update(status=Order.Status.CONFIRMED)
    mark_confirmed.short_description = "Tasdiqlash"

    def mark_delivered(self, request, queryset):
        queryset.update(status=Order.Status.DELIVERED)
    mark_delivered.short_description = "Yetkazildi deb belgilash"

    def mark_cancelled(self, request, queryset):
        queryset.update(status=Order.Status.CANCELLED)
    mark_cancelled.short_description = "Bekor qilish"
