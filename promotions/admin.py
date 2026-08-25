from django.contrib import admin
from django.utils.html import format_html
from .models import Promotion


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = [
        'banner_preview', 'title', 'discount_percent',
        'is_active', 'is_currently_active', 'start_date', 'end_date', 'order'
    ]
    list_editable = ['is_active', 'order']
    list_filter = ['is_active']
    search_fields = ['title', 'description']
    readonly_fields = ['created_at', 'updated_at']

    def banner_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="80" height="45" style="object-fit:cover;border-radius:4px;">',
                obj.image.url
            )
        return '—'
    banner_preview.short_description = 'Banner'

    def is_currently_active(self, obj):
        active = obj.is_currently_active
        icon = '✅' if active else '❌'
        return format_html('<span>{}</span>', icon)
    is_currently_active.short_description = 'Hozir aktiv'
