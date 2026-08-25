"""
Orders app models - Order, OrderItem
"""

from django.db import models
from django.core.validators import MinValueValidator
from django.utils.translation import gettext_lazy as _


class Order(models.Model):

    class Status(models.TextChoices):
        NEW = 'new', _('Yangi')
        CONFIRMED = 'confirmed', _('Tasdiqlangan')
        PREPARING = 'preparing', _('Tayyorlanmoqda')
        SHIPPED = 'shipped', _('Yetkazilmoqda')
        DELIVERED = 'delivered', _('Yetkazildi')
        CANCELLED = 'cancelled', _('Bekor qilindi')

    STATUS_BADGE = {
        'new': 'primary',
        'confirmed': 'info',
        'preparing': 'warning',
        'shipped': 'secondary',
        'delivered': 'success',
        'cancelled': 'danger',
    }

    user = models.ForeignKey(
        'users.User', on_delete=models.SET_NULL, null=True,
        related_name='orders', verbose_name=_('Foydalanuvchi')
    )
    first_name = models.CharField(_('Ism'), max_length=64)
    last_name = models.CharField(_('Familiya'), max_length=64)
    phone = models.CharField(_('Telefon'), max_length=20)
    address = models.TextField(_('Manzil'))
    note = models.TextField(_('Izoh'), blank=True)
    status = models.CharField(
        _('Holat'), max_length=20,
        choices=Status.choices, default=Status.NEW
    )
    total_price = models.DecimalField(
        _('Umumiy summa'), max_digits=14, decimal_places=0,
        default=0, validators=[MinValueValidator(0)]
    )
    created_at = models.DateTimeField(_('Buyurtma sanasi'), auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Buyurtma')
        verbose_name_plural = _('Buyurtmalar')
        ordering = ['-created_at']

    def __str__(self):
        return f"Buyurtma #{self.id} — {self.first_name} {self.last_name}"

    def get_status_badge(self):
        return self.STATUS_BADGE.get(self.status, 'secondary')

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE,
        related_name='items', verbose_name=_('Buyurtma')
    )
    product = models.ForeignKey(
        'products.Product', on_delete=models.SET_NULL, null=True,
        verbose_name=_('Mahsulot')
    )
    product_name = models.CharField(_('Mahsulot nomi'), max_length=200)
    product_image = models.CharField(_('Rasm URL'), max_length=500, blank=True)
    price = models.DecimalField(
        _('Narx'), max_digits=12, decimal_places=0,
        validators=[MinValueValidator(0)]
    )
    quantity = models.PositiveIntegerField(_('Soni'), default=1)

    class Meta:
        verbose_name = _('Buyurtma elementi')
        verbose_name_plural = _('Buyurtma elementlari')

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"

    @property
    def subtotal(self):
        return self.price * self.quantity
