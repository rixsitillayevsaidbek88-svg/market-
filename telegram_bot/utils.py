"""
Telegram bot utility functions - send notifications to admins.
All tokens come from Django settings (loaded from .env).
"""

import logging
import requests
from django.conf import settings

logger = logging.getLogger('telegram_bot')


def _send_message(chat_id: str, text: str, reply_markup=None) -> bool:
    """Low-level Telegram sendMessage via HTTP API."""
    token = settings.TELEGRAM_BOT_TOKEN
    if not token or not chat_id:
        logger.warning("Telegram token or chat_id not configured.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        'chat_id': chat_id,
        'text': text,
        'parse_mode': 'HTML',
    }
    if reply_markup:
        import json
        payload['reply_markup'] = json.dumps(reply_markup)

    try:
        resp = requests.post(url, json=payload, timeout=10)
        if not resp.ok:
            logger.error(f"Telegram API error: {resp.status_code} - {resp.text}")
            return False
        return True
    except requests.RequestException as e:
        logger.error(f"Telegram request failed: {e}")
        return False


def notify_new_user(user):
    """Send notification to admin when a new user registers."""
    chat_id = settings.TELEGRAM_ADMIN_CHAT_ID
    if not chat_id:
        return

    text = (
        f"🆕 <b>Yangi foydalanuvchi ro'yxatdan o'tdi</b>\n\n"
        f"👤 <b>Ism:</b> {user.first_name}\n"
        f"👤 <b>Familiya:</b> {user.last_name}\n"
        f"📱 <b>Telefon:</b> {user.phone}\n"
        f"🔖 <b>Username:</b> @{user.username}\n"
        f"📅 <b>Sana:</b> {user.created_at.strftime('%d.%m.%Y %H:%M') if user.created_at else '—'}\n\n"
        f"⏳ <b>Holat:</b> Tasdiqlash kutilmoqda"
    )

    inline_keyboard = {
        'inline_keyboard': [[
            {'text': '✅ Tasdiqlash', 'callback_data': f'approve_user_{user.id}'},
            {'text': '❌ Rad etish', 'callback_data': f'reject_user_{user.id}'},
            {'text': '🚫 Bloklash', 'callback_data': f'block_user_{user.id}'},
        ]]
    }
    _send_message(chat_id, text, reply_markup=inline_keyboard)


def notify_new_order(order):
    """Send notification to admin when a new order is placed."""
    chat_id = settings.TELEGRAM_ADMIN_CHAT_ID
    if not chat_id:
        return

    # Build items list
    items_text = ''
    for item in order.items.all():
        items_text += f"  • {item.product_name} × {item.quantity} — {item.subtotal:,.0f} so'm\n"

    text = (
        f"🛍 <b>YANGI BUYURTMA</b>\n\n"
        f"📋 <b>Buyurtma ID:</b> #{order.id}\n\n"
        f"👤 <b>Mijoz:</b> {order.first_name} {order.last_name}\n"
        f"📱 <b>Telefon:</b> {order.phone}\n\n"
        f"🛒 <b>Mahsulotlar:</b>\n{items_text}\n"
        f"💰 <b>Umumiy summa:</b> {order.total_price:,.0f} so'm\n\n"
        f"📍 <b>Manzil:</b> {order.address}\n"
        f"📝 <b>Izoh:</b> {order.note or '—'}\n\n"
        f"⏰ <b>Vaqt:</b> {order.created_at.strftime('%d.%m.%Y %H:%M')}"
    )
    _send_message(chat_id, text)


def notify_user_status_change(user, action: str):
    """Notify user (if they have telegram_id) about their status change."""
    if not user.telegram_id:
        return

    messages_map = {
        'approve': (
            "✅ <b>Tabriklaymiz!</b>\n\n"
            "Sizning hisobingiz tasdiqlandi. Endi saytdan to'liq foydalanishingiz mumkin.\n\n"
            f"🔗 <a href='{settings.SITE_URL}'>AccessoryShop</a>"
        ),
        'reject': (
            "❌ <b>Kechirasiz</b>\n\n"
            "Sizning ro'yxatdan o'tish arizangiz rad etildi.\n"
            "Qo'shimcha ma'lumot uchun administrator bilan bog'laning."
        ),
        'block': (
            "🚫 <b>Hisobingiz bloklandi</b>\n\n"
            "Qo'shimcha ma'lumot uchun administrator bilan bog'laning."
        ),
        'unblock': (
            "✅ <b>Hisobingiz tiklandi</b>\n\n"
            "Hisobingiz blokdan chiqarildi. Saytga kirishingiz mumkin."
        ),
    }
    msg = messages_map.get(action)
    if msg:
        _send_message(str(user.telegram_id), msg)
