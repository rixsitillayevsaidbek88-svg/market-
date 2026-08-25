"""
Products app URL patterns.
"""

from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    # Product listing & search
    path('', views.ProductListView.as_view(), name='list'),
    path('search/', views.ProductListView.as_view(), name='search'),
    path('search/suggest/', views.SearchSuggestView.as_view(), name='search_suggest'),
    path('category/<slug:slug>/', views.CategoryView.as_view(), name='category'),

    # Favorites
    path('favorites/', views.FavoritesView.as_view(), name='favorites'),
    path('<int:pk>/favorite/', views.ToggleFavoriteView.as_view(), name='toggle_favorite'),

    # Cart
    path('cart/', views.CartView.as_view(), name='cart'),
    path('cart/add/<int:pk>/', views.AddToCartView.as_view(), name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.UpdateCartView.as_view(), name='update_cart'),
    path('cart/remove/<int:item_id>/', views.RemoveFromCartView.as_view(), name='remove_from_cart'),
    path('cart/clear/', views.ClearCartView.as_view(), name='clear_cart'),

    # Website AI assistant
    path('ai/chat/', views.AIChatView.as_view(), name='ai_chat'),

    # Product detail must remain below all static routes.
    path('<slug:slug>/', views.ProductDetailView.as_view(), name='detail'),
]
