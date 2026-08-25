"""
Promotions app models - Promotion (banner/campaign)
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class Promotion(models.Model):
    title = models.CharField(_('Aksiya nomi'), max_length=200)
    description = models.TextField(_('Qisqa tavsif'), blank=True)
    image = models.ImageField(_('Banner rasmi'), upload_to='promotions/')
    discount_percent = models.PositiveIntegerField(
        _('Chegirma (%)'), default=0,
        validators=[MaxValueValidator(100)]
    )
    button_text = models.CharField(
        _('Tugma matni'), max_length=50, default='Xarid qilish'
    )
    button_url = models.CharField(
        _('Tugma havolasi'), max_length=255, default='/products/',
        help_text=_('Masalan: /products/?has_discount=on')
    )
    is_active = models.BooleanField(_('Aktiv'), default=True)
    order = models.PositiveIntegerField(_('Tartib'), default=0)
    start_date = models.DateTimeField(_('Boshlanish sanasi'))
    end_date = models.DateTimeField(_('Tugash sanasi'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Aksiya')
        verbose_name_plural = _('Aksiyalar')
        ordering = ['order', '-created_at']

    def __str__(self):
        return self.title

    @property
    def is_currently_active(self):
        now = timezone.now()
        return self.is_active and self.start_date <= now <= self.end_date

    @property
    def days_left(self):
        now = timezone.now()
        if self.end_date > now:
            delta = self.end_date - now
            return delta.days
        return 0
