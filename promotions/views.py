"""
Promotions app views - public promotion pages.
"""

from django.shortcuts import render, get_object_or_404
from django.views import View
from django.utils import timezone
from .models import Promotion


class PromotionListView(View):
    template_name = 'promotions/list.html'

    def get(self, request):
        now = timezone.now()
        active_promotions = Promotion.objects.filter(
            is_active=True,
            start_date__lte=now,
            end_date__gte=now,
        ).order_by('order')
        past_promotions = Promotion.objects.filter(
            end_date__lt=now,
        ).order_by('-end_date')[:6]
        return render(request, self.template_name, {
            'active_promotions': active_promotions,
            'past_promotions': past_promotions,
        })


class PromotionDetailView(View):
    template_name = 'promotions/detail.html'

    def get(self, request, pk):
        promo = get_object_or_404(Promotion, pk=pk)
        return render(request, self.template_name, {'promo': promo})
