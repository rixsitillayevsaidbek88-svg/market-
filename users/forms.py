"""
Users app forms - Registration, Login, Profile Edit
"""

import re
from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import User


# =============================================
# VALIDATORS
# =============================================

def validate_name(value):
    """Name must contain only letters (Latin, Cyrillic, Uzbek)."""
    if not re.match(r'^[A-Za-zА-Яа-яЁёҒғҚқҲҳЎўҚқ\' \-]+$', value):
        raise ValidationError(
            _("Faqat harflar kiritish mumkin. Raqam va maxsus belgilar mumkin emas.")
        )
    if len(value.strip()) < 2:
        raise ValidationError(_("Kamida 2 ta harf bo'lishi kerak."))


def validate_uzbek_phone(value):
    """Validate Uzbekistan phone number: +998XXXXXXXXX"""
    phone = value.replace(' ', '').replace('-', '')
    pattern = r'^\+998(90|91|93|94|95|97|98|99|33|88|77|71|70|72|74|75|76|78|79)\d{7}$'
    if not re.match(pattern, phone):
        raise ValidationError(
            _("To'g'ri O'zbekiston telefon raqamini kiriting. Format: +998 XX XXX XX XX")
        )
    return phone


# =============================================
# REGISTRATION FORM
# =============================================

class RegistrationForm(forms.ModelForm):
    password1 = forms.CharField(
        label=_('Parol'),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Kamida 8 ta belgi',
            'id': 'id_password1',
        }),
        min_length=8,
        help_text=_('Kamida 8 ta belgi, raqam va harf aralashgan bo\'lsin.')
    )
    password2 = forms.CharField(
        label=_('Parolni tasdiqlang'),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Parolni qayta kiriting',
            'id': 'id_password2',
        })
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'phone', 'password1', 'password2']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Masalan: Ali',
                'autocomplete': 'given-name',
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Masalan: Karimov',
                'autocomplete': 'family-name',
            }),
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Foydalanuvchi nomi',
                'autocomplete': 'username',
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+998 99 475 57 50',
                'id': 'phone-input',
                'autocomplete': 'tel',
            }),
        }
        labels = {
            'first_name': _('Ism'),
            'last_name': _('Familiya'),
            'username': _('Username'),
            'phone': _('Telefon raqam'),
        }

    def clean_first_name(self):
        value = self.cleaned_data.get('first_name', '').strip()
        validate_name(value)
        return value.title()

    def clean_last_name(self):
        value = self.cleaned_data.get('last_name', '').strip()
        validate_name(value)
        return value.title()

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        phone = validate_uzbek_phone(phone)
        if User.objects.filter(phone=phone).exists():
            raise ValidationError(_("Bu telefon raqam allaqachon ro'yxatdan o'tgan."))
        return phone

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError(_("Bu username band. Boshqasini tanlang."))
        if not re.match(r'^[a-zA-Z0-9_]{3,32}$', username):
            raise ValidationError(
                _("Username faqat lotin harflari, raqamlar va _ dan iborat bo'lishi kerak (3-32 belgi).")
            )
        return username.lower()

    def clean_password1(self):
        password = self.cleaned_data.get('password1', '')
        if len(password) < 8:
            raise ValidationError(_("Parol kamida 8 ta belgi bo'lishi kerak."))
        if password.isdigit():
            raise ValidationError(_("Parol faqat raqamlardan iborat bo'lmasin."))
        return password

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', _("Parollar mos kelmadi."))
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        user.status = User.Status.PENDING
        user.is_active = True  # Active but status=pending blocks full access
        if commit:
            user.save()
        return user


# =============================================
# LOGIN FORM
# =============================================

class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label=_('Username'),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username',
            'autofocus': True,
            'autocomplete': 'username',
        })
    )
    password = forms.CharField(
        label=_('Parol'),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Parolingiz',
            'autocomplete': 'current-password',
        })
    )
    remember_me = forms.BooleanField(
        label=_('Meni eslab qol'),
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )


# =============================================
# PROFILE EDIT FORM
# =============================================

class ProfileEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone', 'avatar']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'id': 'phone-input',
            }),
            'avatar': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }

    def clean_first_name(self):
        value = self.cleaned_data.get('first_name', '').strip()
        validate_name(value)
        return value.title()

    def clean_last_name(self):
        value = self.cleaned_data.get('last_name', '').strip()
        validate_name(value)
        return value.title()

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        phone = validate_uzbek_phone(phone)
        qs = User.objects.filter(phone=phone).exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError(_("Bu telefon raqam boshqa foydalanuvchiga tegishli."))
        return phone


# =============================================
# ADMIN USER MANAGEMENT FORM
# =============================================

class AdminUserActionForm(forms.Form):
    ACTION_CHOICES = [
        ('approve', _('Tasdiqlash')),
        ('reject', _('Rad etish')),
        ('block', _('Bloklash')),
        ('unblock', _('Blokni ochish')),
    ]
    action = forms.ChoiceField(choices=ACTION_CHOICES)
    note = forms.CharField(
        label=_('Izoh'),
        required=False,
        widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-control'})
    )
