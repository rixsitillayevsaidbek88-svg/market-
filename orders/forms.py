"""
Orders app forms - CheckoutForm
"""

import re
from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from .models import Order


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['first_name', 'last_name', 'phone', 'address', 'note']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ismingiz',
                'autocomplete': 'given-name',
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Familiyangiz',
                'autocomplete': 'family-name',
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+998 XX XXX XX XX',
                'id': 'checkout-phone',
                'autocomplete': 'tel',
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'To\'liq manzil: shahar, ko\'cha, uy',
            }),
            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Qo\'shimcha izoh (ixtiyoriy)',
            }),
        }
        labels = {
            'first_name': _('Ism'),
            'last_name': _('Familiya'),
            'phone': _('Telefon raqam'),
            'address': _('Manzil'),
            'note': _('Izoh'),
        }

    def clean_phone(self):
        from users.forms import validate_uzbek_phone
        phone = self.cleaned_data.get('phone', '').strip()
        return validate_uzbek_phone(phone)

    def clean_first_name(self):
        from users.forms import validate_name
        value = self.cleaned_data.get('first_name', '').strip()
        validate_name(value)
        return value.title()

    def clean_last_name(self):
        from users.forms import validate_name
        value = self.cleaned_data.get('last_name', '').strip()
        validate_name(value)
        return value.title()
