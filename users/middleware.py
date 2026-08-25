"""
Admin panel uchun vaqtga bog'liq parol darvozasi (password gate).

Har 6 soatda /admin-panel/ ga kirishda parol so'raladi (Django login'idan
tashqari qo'shimcha himoya qatlami).
"""
import time

from django.conf import settings
from django.shortcuts import redirect

ADMIN_PANEL_PREFIX = '/admin-panel/'
ADMIN_PANEL_UNLOCK_PATH = '/admin-panel/unlock/'


class AdminPanelPasswordGateMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(ADMIN_PANEL_PREFIX) and request.path != ADMIN_PANEL_UNLOCK_PATH:
            unlocked_at = request.session.get('admin_panel_unlocked_at')
            ttl = getattr(settings, 'ADMIN_PANEL_GATE_SECONDS', 6 * 60 * 60)
            if not unlocked_at or (time.time() - unlocked_at) > ttl:
                request.session['admin_panel_next'] = request.get_full_path()
                return redirect(ADMIN_PANEL_UNLOCK_PATH)
        return self.get_response(request)
