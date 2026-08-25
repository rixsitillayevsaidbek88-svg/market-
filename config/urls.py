"""
Main URL configuration for AccessoryShop marketplace.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView

from users import admin_views

# Customize admin site
admin.site.site_header = 'AccessoryShop Admin'
admin.site.site_title = 'AccessoryShop'
admin.site.index_title = 'Boshqaruv paneli'

urlpatterns = [
    # Django admin
    path('django-admin/', admin.site.urls),

    # Admin panel password gate (har 6 soatda parol so'raydi)
    path('admin-panel/unlock/', admin_views.AdminPanelUnlockView.as_view(), name='admin_panel_unlock'),

    # Custom admin dashboard
    path('admin-panel/', include('users.admin_urls', namespace='admin_panel')),

    # Users (auth + profile)
    path('users/', include('users.urls', namespace='users')),

    # Products (catalog, search, detail)
    path('products/', include('products.urls', namespace='products')),

    # Orders (cart, checkout, my orders)
    path('orders/', include('orders.urls', namespace='orders')),

    # Promotions (banners, deals)
    path('promotions/', include('promotions.urls', namespace='promotions')),

    # Telegram bot webhook
    path('telegram/', include('telegram_bot.urls', namespace='telegram')),

    # Home page
    path('', include('products.home_urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Custom error handlers
handler404 = 'products.views.handler_404'
handler500 = 'products.views.handler_500'
