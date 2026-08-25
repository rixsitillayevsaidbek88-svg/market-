"""
Django admin configuration for Users app.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, AdminAction, Notification


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'get_full_name', 'phone', 'status', 'is_staff', 'created_at']
    list_filter = ['status', 'is_staff', 'is_superuser', 'created_at']
    search_fields = ['username', 'first_name', 'last_name', 'phone', 'email']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at', 'last_login']

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Shaxsiy ma\'lumotlar'), {'fields': ('first_name', 'last_name', 'email', 'phone', 'avatar')}),
        (_('Holat'), {'fields': ('status', 'telegram_id')}),
        (_('Ruxsatlar'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('Muhim sanalar'), {'fields': ('last_login', 'created_at', 'updated_at')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'first_name', 'last_name', 'phone', 'email', 'password1', 'password2', 'status'),
        }),
    )

    actions = ['approve_users', 'reject_users', 'block_users']

    def approve_users(self, request, queryset):
        queryset.update(status=User.Status.APPROVED)
        self.message_user(request, f"{queryset.count()} foydalanuvchi tasdiqlandi.")
    approve_users.short_description = "Tanlanganlari tasdiqlash"

    def reject_users(self, request, queryset):
        queryset.update(status=User.Status.REJECTED)
        self.message_user(request, f"{queryset.count()} foydalanuvchi rad etildi.")
    reject_users.short_description = "Tanlanganlari rad etish"

    def block_users(self, request, queryset):
        queryset.update(status=User.Status.BLOCKED)
        self.message_user(request, f"{queryset.count()} foydalanuvchi bloklandi.")
    block_users.short_description = "Tanlanganlari bloklash"


@admin.register(AdminAction)
class AdminActionAdmin(admin.ModelAdmin):
    list_display = ['admin', 'target_user', 'action', 'created_at']
    list_filter = ['action', 'created_at']
    search_fields = ['admin__username', 'target_user__username']
    readonly_fields = ['created_at']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read']
    search_fields = ['title', 'message']
    readonly_fields = ['created_at']
