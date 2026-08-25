"""
Users app models - Custom User, Profile, AdminAction, Notification
"""

import re
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    """
    Custom User model with Uzbekistan phone, approval system.
    """

    class Status(models.TextChoices):
        PENDING = 'pending', _('Kutilmoqda')
        APPROVED = 'approved', _('Tasdiqlangan')
        REJECTED = 'rejected', _('Rad etilgan')
        BLOCKED = 'blocked', _('Bloklangan')

    # Override first/last name with validators
    first_name = models.CharField(
        _('Ism'), max_length=64,
        validators=[
            RegexValidator(
                regex=r'^[A-Za-zА-Яа-яЁёҒғҚқҲҳЎўҚқ\' \-]+$',
                message=_("Ismda faqat harflar bo'lishi mumkin.")
            )
        ]
    )
    last_name = models.CharField(
        _('Familiya'), max_length=64,
        validators=[
            RegexValidator(
                regex=r'^[A-Za-zА-Яа-яЁёҒғҚқҲҳЎўҚқ\' \-]+$',
                message=_("Familiyada faqat harflar bo'lishi mumkin.")
            )
        ]
    )
    phone = models.CharField(
        _('Telefon raqam'), max_length=20, unique=True,
        validators=[
            RegexValidator(
                regex=r'^\+998[0-9]{9}$',
                message=_("Telefon raqam +998XXXXXXXXX formatida bo'lishi kerak.")
            )
        ]
    )
    status = models.CharField(
        _('Holat'), max_length=20,
        choices=Status.choices, default=Status.PENDING
    )
    avatar = models.ImageField(
        _('Profil rasmi'), upload_to='avatars/', null=True, blank=True
    )
    telegram_id = models.BigIntegerField(
        _('Telegram ID'), null=True, blank=True, unique=True
    )
    created_at = models.DateTimeField(_('Ro\'yxatdan o\'tgan sana'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Yangilangan sana'), auto_now=True)

    # Required fields for createsuperuser
    REQUIRED_FIELDS = ['email', 'first_name', 'last_name', 'phone']

    class Meta:
        verbose_name = _('Foydalanuvchi')
        verbose_name_plural = _('Foydalanuvchilar')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_full_name()} ({self.username})"

    @property
    def is_approved(self):
        return self.status == self.Status.APPROVED

    @property
    def is_pending(self):
        return self.status == self.Status.PENDING

    @property
    def is_blocked(self):
        return self.status == self.Status.BLOCKED

    @property
    def is_rejected(self):
        return self.status == self.Status.REJECTED

    def get_status_badge_class(self):
        classes = {
            'pending': 'warning',
            'approved': 'success',
            'rejected': 'danger',
            'blocked': 'dark',
        }
        return classes.get(self.status, 'secondary')

    def get_avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return '/static/images/default-avatar.svg'


class AdminAction(models.Model):
    """
    Log of all admin actions on users.
    """

    class Action(models.TextChoices):
        APPROVE = 'approve', _('Tasdiqlandi')
        REJECT = 'reject', _('Rad etildi')
        BLOCK = 'block', _('Bloklandi')
        UNBLOCK = 'unblock', _('Blok ochildi')
        DELETE = 'delete', _('O\'chirildi')

    admin = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True,
        related_name='admin_actions', verbose_name=_('Admin')
    )
    target_user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True,
        related_name='received_actions', verbose_name=_('Foydalanuvchi')
    )
    action = models.CharField(
        _('Harakat'), max_length=20, choices=Action.choices
    )
    note = models.TextField(_('Izoh'), blank=True)
    created_at = models.DateTimeField(_('Sana'), auto_now_add=True)

    class Meta:
        verbose_name = _('Admin harakati')
        verbose_name_plural = _('Admin harakatlari')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.admin} → {self.target_user}: {self.get_action_display()}"


class Notification(models.Model):
    """
    In-app notifications for admin dashboard.
    """

    class Type(models.TextChoices):
        NEW_USER = 'new_user', _('Yangi foydalanuvchi')
        NEW_ORDER = 'new_order', _('Yangi buyurtma')
        NEW_PRODUCT = 'new_product', _('Yangi mahsulot')
        ORDER_STATUS = 'order_status', _('Buyurtma holati')
        SYSTEM = 'system', _('Tizim')

    user = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='notifications', verbose_name=_('Foydalanuvchi'),
        null=True, blank=True
    )
    notification_type = models.CharField(
        _('Tur'), max_length=30, choices=Type.choices
    )
    title = models.CharField(_('Sarlavha'), max_length=200)
    message = models.TextField(_('Xabar'))
    is_read = models.BooleanField(_('O\'qildi'), default=False)
    link = models.CharField(_('Havola'), max_length=255, blank=True)
    created_at = models.DateTimeField(_('Sana'), auto_now_add=True)

    class Meta:
        verbose_name = _('Bildirishnoma')
        verbose_name_plural = _('Bildirishnomalar')
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_notification_type_display()}] {self.title}"

    @classmethod
    def create_for_admins(cls, notification_type, title, message, link=''):
        """Create notification visible to all admins."""
        return cls.objects.create(
            user=None,
            notification_type=notification_type,
            title=title,
            message=message,
            link=link,
        )
