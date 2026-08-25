"""
Products app models - Category, Product, ProductImage, Favorite, Cart, CartItem
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(_('Nomi'), max_length=100)
    slug = models.SlugField(_('Slug'), max_length=120, unique=True, blank=True)
    icon = models.CharField(_('Ikonka (Font Awesome)'), max_length=50, blank=True,
                            help_text='Masalan: fa-watch')
    image = models.ImageField(_('Rasm'), upload_to='categories/', null=True, blank=True)
    description = models.TextField(_('Tavsif'), blank=True)
    is_active = models.BooleanField(_('Aktiv'), default=True)
    order = models.PositiveIntegerField(_('Tartib'), default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Kategoriya')
        verbose_name_plural = _('Kategoriyalar')
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('products:category', kwargs={'slug': self.slug})

    @property
    def product_count(self):
        return self.products.filter(is_active=True).count()


class Product(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True,
        related_name='products', verbose_name=_('Kategoriya')
    )
    name = models.CharField(_('Nomi'), max_length=200)
    slug = models.SlugField(_('Slug'), max_length=220, unique=True, blank=True)
    description = models.TextField(_('Tavsif'), blank=True)
    image = models.ImageField(_('Asosiy rasm'), upload_to='products/')
    price = models.DecimalField(
        _('Narx (so\'m)'), max_digits=12, decimal_places=0,
        validators=[MinValueValidator(0)]
    )
    old_price = models.DecimalField(
        _('Eski narx'), max_digits=12, decimal_places=0,
        null=True, blank=True, validators=[MinValueValidator(0)]
    )
    discount = models.PositiveIntegerField(
        _('Chegirma (%)'), default=0,
        validators=[MaxValueValidator(100)]
    )
    stock = models.PositiveIntegerField(_('Mavjud soni'), default=0)
    sold_count = models.PositiveIntegerField(_('Sotilgan soni'), default=0)
    rating = models.DecimalField(
        _('Reyting'), max_digits=3, decimal_places=1,
        default=0, validators=[MinValueValidator(0), MaxValueValidator(5)]
    )
    review_count = models.PositiveIntegerField(_('Izohlar soni'), default=0)
    is_active = models.BooleanField(_('Aktiv'), default=True)
    is_featured = models.BooleanField(_('Tanlangan'), default=False)
    created_at = models.DateTimeField(_('Qo\'shilgan sana'), auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Mahsulot')
        verbose_name_plural = _('Mahsulotlar')
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        # Auto-calculate discount if old_price set
        if self.old_price and self.old_price > self.price:
            self.discount = int(((self.old_price - self.price) / self.old_price) * 100)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('products:detail', kwargs={'slug': self.slug})

    @property
    def is_in_stock(self):
        return self.stock > 0

    @property
    def discount_amount(self):
        if self.old_price and self.old_price > self.price:
            return self.old_price - self.price
        return 0

    @property
    def effective_discount(self):
        if self.old_price and self.old_price > 0:
            return int(((self.old_price - self.price) / self.old_price) * 100)
        return self.discount

    def get_price_display(self):
        return f"{self.price:,.0f} so'm"

    def get_old_price_display(self):
        if self.old_price:
            return f"{self.old_price:,.0f} so'm"
        return None


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE,
        related_name='extra_images', verbose_name=_('Mahsulot')
    )
    image = models.ImageField(_('Rasm'), upload_to='products/gallery/')
    alt_text = models.CharField(_('Alt matn'), max_length=200, blank=True)
    order = models.PositiveIntegerField(_('Tartib'), default=0)

    class Meta:
        verbose_name = _('Mahsulot rasmi')
        verbose_name_plural = _('Mahsulot rasmlari')
        ordering = ['order']

    def __str__(self):
        return f"{self.product.name} - rasm {self.order}"


class Favorite(models.Model):
    user = models.ForeignKey(
        'users.User', on_delete=models.CASCADE,
        related_name='favorites', verbose_name=_('Foydalanuvchi')
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE,
        related_name='favorited_by', verbose_name=_('Mahsulot')
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Sevimli')
        verbose_name_plural = _('Sevimlilar')
        unique_together = ['user', 'product']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} → {self.product.name}"


class Cart(models.Model):
    user = models.OneToOneField(
        'users.User', on_delete=models.CASCADE,
        related_name='cart', verbose_name=_('Foydalanuvchi'),
        null=True, blank=True
    )
    session_key = models.CharField(_('Session key'), max_length=40, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Savatcha')
        verbose_name_plural = _('Savatchalar')

    def __str__(self):
        if self.user:
            return f"{self.user.username} savatchasi"
        return f"Anonim savatcha ({self.session_key})"

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def total_price(self):
        return sum(item.subtotal for item in self.items.all())

    @property
    def total_old_price(self):
        return sum(
            (item.product.old_price or item.product.price) * item.quantity
            for item in self.items.all()
        )

    @property
    def total_discount(self):
        return self.total_old_price - self.total_price


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart, on_delete=models.CASCADE,
        related_name='items', verbose_name=_('Savatcha')
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE,
        verbose_name=_('Mahsulot')
    )
    quantity = models.PositiveIntegerField(_('Soni'), default=1,
                                           validators=[MinValueValidator(1)])
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Savatcha elementi')
        verbose_name_plural = _('Savatcha elementlari')
        unique_together = ['cart', 'product']

    def __str__(self):
        return f"{self.product.name} × {self.quantity}"

    @property
    def subtotal(self):
        return self.product.price * self.quantity
