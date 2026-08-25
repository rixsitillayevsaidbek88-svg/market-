"""
Custom Admin Panel URL patterns.
"""

from django.urls import path
from . import admin_views

app_name = 'admin_panel'

urlpatterns = [
    # Dashboard
    path('', admin_views.DashboardView.as_view(), name='dashboard'),

    # User management
    path('users/', admin_views.UserListView.as_view(), name='user_list'),
    path('users/<int:pk>/', admin_views.UserDetailView.as_view(), name='user_detail'),
    path('users/<int:pk>/action/', admin_views.UserActionView.as_view(), name='user_action'),

    # Product management
    path('products/', admin_views.AdminProductListView.as_view(), name='product_list'),
    path('products/add/', admin_views.AdminProductAddView.as_view(), name='product_add'),
    path('products/<int:pk>/edit/', admin_views.AdminProductEditView.as_view(), name='product_edit'),
    path('products/<int:pk>/delete/', admin_views.AdminProductDeleteView.as_view(), name='product_delete'),
    path('products/<int:pk>/toggle/', admin_views.AdminProductToggleView.as_view(), name='product_toggle'),

    # Category management
    path('categories/', admin_views.AdminCategoryListView.as_view(), name='category_list'),
    path('categories/add/', admin_views.AdminCategoryAddView.as_view(), name='category_add'),
    path('categories/<int:pk>/edit/', admin_views.AdminCategoryEditView.as_view(), name='category_edit'),
    path('categories/<int:pk>/delete/', admin_views.AdminCategoryDeleteView.as_view(), name='category_delete'),

    # Order management
    path('orders/', admin_views.AdminOrderListView.as_view(), name='order_list'),
    path('orders/<int:pk>/', admin_views.AdminOrderDetailView.as_view(), name='order_detail'),
    path('orders/<int:pk>/status/', admin_views.AdminOrderStatusView.as_view(), name='order_status'),

    # Promotions
    path('promotions/', admin_views.AdminPromotionListView.as_view(), name='promotion_list'),
    path('promotions/add/', admin_views.AdminPromotionAddView.as_view(), name='promotion_add'),
    path('promotions/<int:pk>/edit/', admin_views.AdminPromotionEditView.as_view(), name='promotion_edit'),
    path('promotions/<int:pk>/delete/', admin_views.AdminPromotionDeleteView.as_view(), name='promotion_delete'),

    # Notifications (AJAX)
    path('notifications/', admin_views.NotificationsView.as_view(), name='notifications'),
    path('notifications/mark-read/', admin_views.MarkNotificationsReadView.as_view(), name='mark_notifications_read'),

    # Stats API
    path('stats/', admin_views.StatsAPIView.as_view(), name='stats'),
]
