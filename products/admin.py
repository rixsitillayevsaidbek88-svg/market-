"""
Products app Django admin configuration.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Product, ProductImage, Favorite, Cart, CartItem


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3
    fields = ['image', 'alt_text', 'order']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'icon', 'product_count', 'is_active', 'order']
    list_editable = ['is_active', 'order']
    list_filter = ['is_active']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'thumbnail', 'name', 'category', 'price', 'discount',
        'stock', 'sold_count', 'rating', 'is_active', 'created_at'
    ]
    list_editable = ['price', 'stock', 'is_active']
    list_filter = ['category', 'is_active', 'is_featured', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline]
    readonly_fields = ['slug', 'sold_count', 'created_at', 'updated_at']
    fieldsets = (
        ('Asosiy', {'fields': ('name', 'slug', 'category', 'description')}),
        ('Rasm', {'fields': ('image',)}),
        ('Narx', {'fields': ('price', 'old_price', 'discount')}),
        ('Qoldiq', {'fields': ('stock', 'sold_count')}),
        ('Holat', {'fields': ('is_active', 'is_featured', 'rating', 'review_count')}),
        ('Sanalar', {'fields': ('created_at', 'updated_at')}),
    )

    def thumbnail(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit:cover;border-radius:4px;">', obj.image.url)
        return '—'
    thumbnail.short_description = 'Rasm'


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'product__name']


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ['added_at']


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'total_items', 'total_price', 'created_at']
    inlines = [CartItemInline]
    readonly_fields = ['created_at', 'updated_at']
