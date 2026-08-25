from django.urls import path
from . import views

app_name = 'promotions'

urlpatterns = [
    path('', views.PromotionListView.as_view(), name='list'),
    path('<int:pk>/', views.PromotionDetailView.as_view(), name='detail'),
]
