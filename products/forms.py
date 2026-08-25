"""
Products app forms - ProductForm, SearchFilterForm
"""

from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Product, Category


class ProductForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].required = False
        self.fields['image'].required = False
        self.fields['discount'].required = False
        self.fields['discount'].initial = 0

    class Meta:
        model = Product
        fields = [
            'name', 'category', 'description', 'image',
            'price', 'old_price', 'discount', 'stock',
            'is_active', 'is_featured',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Mahsulot nomi'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0'}),
            'old_price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0'}),
            'discount': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'name': _('Mahsulot nomi'),
            'category': _('Kategoriya'),
            'description': _('Tavsif'),
            'image': _('Asosiy rasm'),
            'price': _('Narx (so\'m)'),
            'old_price': _('Eski narx (so\'m)'),
            'discount': _('Chegirma (%)'),
            'stock': _('Mavjud soni'),
            'is_active': _('Aktiv'),
            'is_featured': _('Tanlangan mahsulot'),
        }

    def clean(self):
        cleaned = super().clean()
        price = cleaned.get('price')
        old_price = cleaned.get('old_price')
        if price and old_price and old_price <= price:
            self.add_error('old_price', _("Eski narx joriy narxdan katta bo'lishi kerak."))
        return cleaned


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'icon', 'image', 'description', 'is_active', 'order']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'icon': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'fa-watch'}),
            'image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'order': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }


class SearchFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Mahsulot qidiring...'),
            'id': 'search-input',
        })
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.filter(is_active=True),
        required=False,
        empty_label=_('Barcha kategoriyalar'),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    price_min = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0'})
    )
    price_max = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '10000000'})
    )
    has_discount = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    in_stock = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    min_rating = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5', 'min': '0', 'max': '5'})
    )
    SORT_CHOICES = [
        ('', _('Saralash')),
        ('price_asc', _('Arzonidan qimmatiga')),
        ('price_desc', _('Qimmatidan arzoniga')),
        ('newest', _('Yangi mahsulotlar')),
        ('best_selling', _('Eng ko\'p sotilgan')),
        ('top_rated', _('Eng yuqori reytingli')),
    ]
    sort = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
