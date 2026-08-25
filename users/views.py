"""
Users app views - Registration, Login, Logout, Profile
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.generic import FormView, UpdateView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy

from .models import User, Notification
from .forms import RegistrationForm, LoginForm, ProfileEditForm
from telegram_bot.utils import notify_new_user


# =============================================
# REGISTRATION
# =============================================

class RegisterView(View):
    template_name = 'users/register.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('/')
        form = RegistrationForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        if request.user.is_authenticated:
            return redirect('/')
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create admin notification
            Notification.create_for_admins(
                notification_type=Notification.Type.NEW_USER,
                title=f"Yangi foydalanuvchi: {user.get_full_name()}",
                message=f"{user.username} ro'yxatdan o'tdi. Tasdiqlash kutilmoqda.",
                link=f"/admin-panel/users/{user.pk}/",
            )
            # Send Telegram notification
            notify_new_user(user)
            messages.success(
                request,
                _("Ro'yxatdan muvaffaqiyatli o'tdingiz! Administrator tasdiqlashini kuting.")
            )
            return redirect('users:pending')
        return render(request, self.template_name, {'form': form})


# =============================================
# LOGIN
# =============================================

class LoginView(View):
    template_name = 'users/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return self._redirect_by_status(request.user)
        form = LoginForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        if request.user.is_authenticated:
            return self._redirect_by_status(request.user)

        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.is_blocked:
                messages.error(request, _("Hisobingiz bloklangan. Administrator bilan bog'laning."))
                return render(request, self.template_name, {'form': form})
            if user.is_rejected:
                messages.error(request, _("Arizangiz rad etilgan. Administrator bilan bog'laning."))
                return render(request, self.template_name, {'form': form})

            # Handle "remember me"
            if not form.cleaned_data.get('remember_me'):
                request.session.set_expiry(0)
            else:
                request.session.set_expiry(86400 * 30)

            login(request, user)

            if user.is_pending:
                return redirect('users:pending')

            next_url = request.GET.get('next', '/')
            messages.success(request, _(f"Xush kelibsiz, {user.first_name}!"))
            return redirect(next_url)

        return render(request, self.template_name, {'form': form})

    def _redirect_by_status(self, user):
        if user.is_pending:
            return redirect('users:pending')
        return redirect('/')


# =============================================
# LOGOUT
# =============================================

class LogoutView(View):
    def post(self, request):
        logout(request)
        messages.info(request, _("Tizimdan chiqdingiz."))
        return redirect('users:login')

    def get(self, request):
        # Allow GET logout too
        logout(request)
        return redirect('users:login')


# =============================================
# PENDING APPROVAL PAGE
# =============================================

class PendingView(View):
    template_name = 'users/pending.html'

    def get(self, request):
        user = request.user
        if user.is_authenticated and user.is_approved:
            return redirect('/')
        return render(request, self.template_name)


# =============================================
# PROFILE
# =============================================

@method_decorator(login_required, name='dispatch')
class ProfileView(View):
    template_name = 'users/profile.html'

    def get(self, request):
        if not request.user.is_approved:
            return redirect('users:pending')
        from orders.models import Order
        from products.models import Favorite
        orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
        favorites = Favorite.objects.filter(user=request.user).select_related('product')[:6]
        return render(request, self.template_name, {
            'orders': orders,
            'favorites': favorites,
        })


@method_decorator(login_required, name='dispatch')
class ProfileEditView(View):
    template_name = 'users/profile_edit.html'

    def get(self, request):
        if not request.user.is_approved:
            return redirect('users:pending')
        form = ProfileEditForm(instance=request.user)
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        if not request.user.is_approved:
            return redirect('users:pending')
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, _("Profil muvaffaqiyatli yangilandi."))
            return redirect('users:profile')
        return render(request, self.template_name, {'form': form})
