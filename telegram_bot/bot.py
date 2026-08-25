"""
Telegram Bot handlers using python-telegram-bot v21+.
Run with: python manage.py run_bot
All tokens loaded from Django settings / .env
"""

import logging
import os
import re
import django
from groq import Groq
from asgiref.sync import sync_to_async

# Django setup for standalone script
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.conf import settings
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

logger = logging.getLogger('telegram_bot')

ADMIN_CHAT_ID = settings.TELEGRAM_ADMIN_CHAT_ID


def is_admin(update: Update) -> bool:
    """Check if message sender is the configured admin."""
    chat_id = str(update.effective_chat.id)
    return chat_id == str(ADMIN_CHAT_ID)


# =============================================
# AI (GROQ) HELPER FUNCTION & HANDLER
# =============================================

@sync_to_async
def ask_groq_ai(prompt_text: str) -> str:
    """Groq AI orqali savolga tezkor javob olish."""
    try:
        api_key = getattr(settings, 'GROQ_API_KEY', os.getenv('GROQ_API_KEY'))
        if not api_key:
            return "⚠️ Groq API kaliti sozlanmagan."
            
        client = Groq(api_key=api_key)
        
        completion = client.chat.completions.create(
            model="qwen/qwen3.6-27b",
            messages=[
                {
                    "role": "system", 
                    "content": "Siz TechShop botining aqlli yordamchisiz. Foydalanuvchilarga xushfe'llik bilan o'zbek tilida aniq javob bering."
                },
                {"role": "user", "content": prompt_text}
            ],
            temperature=0.7,
            max_tokens=1024,
        )
        response = completion.choices[0].message.content or ''
        response = re.sub(r'<think>.*?</think>', '', response, flags=re.IGNORECASE | re.DOTALL)
        return response.strip() or "⚠️ AI bo'sh javob qaytardi. Qayta urinib ko'ring."
    except Exception as e:
        logger.error(f"Groq AI xatosi: {e}")
        return "⚠️ Uzr, AI javob berishda xatolik yuz berdi. Birozdan so'ng qayta urinib ko'ring."


async def ai_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchining har qanday matnli xabariga Groq AI orqali javob berish"""
    user_text = update.message.text
    
    # Bot 'yozmoqda...' indikatorini ko'rsatadi
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    
    # Groq AI'dan javob olish
    ai_response = await ask_groq_ai(user_text)
    
    # Javobni yuborish
    await update.message.reply_text(ai_response)


# =============================================
# HELPER FUNCTIONS FOR SYNC ORM OPERATIONS
# =============================================

@sync_to_async
def get_users_stats():
    from users.models import User
    total = User.objects.filter(is_staff=False).count()
    pending = User.objects.filter(status=User.Status.PENDING).count()
    approved = User.objects.filter(status=User.Status.APPROVED).count()
    blocked = User.objects.filter(status=User.Status.BLOCKED).count()
    return total, pending, approved, blocked


@sync_to_async
def get_orders_stats():
    from orders.models import Order
    from django.db.models import Sum

    total = Order.objects.count()
    new = Order.objects.filter(status=Order.Status.NEW).count()
    delivered = Order.objects.filter(status=Order.Status.DELIVERED).count()
    revenue = Order.objects.filter(
        status__in=[Order.Status.DELIVERED, Order.Status.CONFIRMED]
    ).aggregate(total=Sum('total_price'))['total'] or 0
    return total, new, delivered, revenue


@sync_to_async
def get_pending_users_list():
    from users.models import User
    pending_users = list(User.objects.filter(status=User.Status.PENDING).order_by('-created_at')[:10])
    return [
        {
            'id': u.id,
            'first_name': u.first_name,
            'last_name': u.last_name,
            'username': u.username,
            'phone': u.phone,
            'created_at': u.created_at.strftime('%d.%m.%Y %H:%M')
        }
        for u in pending_users
    ]


@sync_to_async
def get_full_stats():
    from users.models import User
    from orders.models import Order
    from products.models import Product
    from django.db.models import Sum
    from django.utils import timezone

    today = timezone.now().date()
    users_cnt = User.objects.filter(is_staff=False).count()
    pending_cnt = User.objects.filter(status=User.Status.PENDING).count()
    prod_cnt = Product.objects.filter(is_active=True).count()
    orders_cnt = Order.objects.count()
    new_orders = Order.objects.filter(status=Order.Status.NEW).count()
    today_orders = Order.objects.filter(created_at__date=today).count()
    revenue = Order.objects.filter(
        status__in=[Order.Status.DELIVERED, Order.Status.CONFIRMED]
    ).aggregate(t=Sum('total_price'))['t'] or 0

    return users_cnt, pending_cnt, prod_cnt, orders_cnt, new_orders, today_orders, revenue


@sync_to_async
def process_user_status_change(user_id, action):
    from users.models import User
    try:
        target_user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return None, "❌ Foydalanuvchi topilmadi."

    action_map = {
        'approve': (User.Status.APPROVED, '✅ Tasdiqlandi'),
        'reject': (User.Status.REJECTED, '❌ Rad etildi'),
        'block': (User.Status.BLOCKED, '🚫 Bloklandi'),
    }

    if action not in action_map:
        return None, "❌ Noma'lum amal."

    new_status, result_text = action_map[action]
    target_user.status = new_status
    target_user.save(update_fields=['status'])

    try:
        from telegram_bot.utils import notify_user_status_change
        notify_user_status_change(target_user, action)
    except Exception as e:
        logger.error(f"Bildirishnoma yuborishda xato: {e}")

    user_info = f"👤 <b>{target_user.first_name} {target_user.last_name}</b> (@{target_user.username})"
    return f"{result_text}\n\n{user_info}", None


# =============================================
# COMMAND HANDLERS
# =============================================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = (
        f"👋 Salom, <b>{user.first_name}</b>!\n\n"
        f"🏪 <b>TechShop</b> botiga xush kelibsiz.\n\n"
        f"📋 <b>Mavjud buyruqlar:</b>\n"
        f"/admin — Admin paneli\n"
        f"/users — Foydalanuvchilar\n"
        f"/orders — Buyurtmalar\n"
        f"/pending — Kutayotganlar\n"
        f"/stats — Statistika\n\n"
        f"💬 Meni AI yordamchingiz deb biling. Xohlagan savolingizni yozib yuborishingiz mumkin!"
    )
    await update.message.reply_html(text)


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("⛔ Sizda admin huquqi yo'q.")
        return

    keyboard = [
        [
            InlineKeyboardButton("👥 Foydalanuvchilar", callback_data="cmd_users"),
            InlineKeyboardButton("🛍 Buyurtmalar", callback_data="cmd_orders"),
        ],
        [
            InlineKeyboardButton("⏳ Kutayotganlar", callback_data="cmd_pending"),
            InlineKeyboardButton("📊 Statistika", callback_data="cmd_stats"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_html(
        "🔧 <b>Admin Paneli</b>\n\nQuyidagi bo'limlardan birini tanlang:",
        reply_markup=reply_markup
    )


async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("⛔ Sizda admin huquqi yo'q.")
        return

    total, pending, approved, blocked = await get_users_stats()

    text = (
        f"👥 <b>Foydalanuvchilar</b>\n\n"
        f"📊 Jami: <b>{total}</b>\n"
        f"⏳ Kutayotgan: <b>{pending}</b>\n"
        f"✅ Tasdiqlangan: <b>{approved}</b>\n"
        f"🚫 Bloklangan: <b>{blocked}</b>"
    )
    await update.message.reply_html(text)


async def orders_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("⛔ Sizda admin huquqi yo'q.")
        return

    total, new, delivered, revenue = await get_orders_stats()

    text = (
        f"🛍 <b>Buyurtmalar</b>\n\n"
        f"📊 Jami: <b>{total}</b>\n"
        f"🆕 Yangi: <b>{new}</b>\n"
        f"✅ Yetkazildi: <b>{delivered}</b>\n"
        f"💰 Daromad: <b>{revenue:,.0f} so'm</b>"
    )
    await update.message.reply_html(text)


async def pending_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("⛔ Sizda admin huquqi yo'q.")
        return

    pending_users = await get_pending_users_list()

    if not pending_users:
        await update.message.reply_html("✅ Hozircha kutayotgan foydalanuvchi yo'q.")
        return

    for user in pending_users:
        text = (
            f"⏳ <b>Kutayotgan foydalanuvchi</b>\n\n"
            f"👤 <b>Ism:</b> {user['first_name']} {user['last_name']}\n"
            f"🔖 <b>Username:</b> @{user['username']}\n"
            f"📱 <b>Telefon:</b> {user['phone']}\n"
            f"📅 <b>Sana:</b> {user['created_at']}"
        )
        keyboard = [[
            InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"approve_user_{user['id']}"),
            InlineKeyboardButton("❌ Rad etish", callback_data=f"reject_user_{user['id']}"),
            InlineKeyboardButton("🚫 Bloklash", callback_data=f"block_user_{user['id']}"),
        ]]
        await update.message.reply_html(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("⛔ Sizda admin huquqi yo'q.")
        return

    users_cnt, pending_cnt, prod_cnt, orders_cnt, new_orders, today_orders, revenue = await get_full_stats()

    text = (
        f"📊 <b>Statistika</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{users_cnt}</b>\n"
        f"⏳ Kutayotganlar: <b>{pending_cnt}</b>\n\n"
        f"📦 Mahsulotlar: <b>{prod_cnt}</b>\n\n"
        f"🛍 Jami buyurtmalar: <b>{orders_cnt}</b>\n"
        f"🆕 Yangi buyurtmalar: <b>{new_orders}</b>\n"
        f"✅ Bugungi buyurtmalar: <b>{today_orders}</b>\n\n"
        f"💰 Jami daromad: <b>{revenue:,.0f} so'm</b>"
    )
    await update.message.reply_html(text)


# =============================================
# CALLBACK QUERY HANDLER
# =============================================

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data == "cmd_users":
        total, pending, _, _ = await get_users_stats()
        await query.edit_message_text(
            f"👥 <b>Foydalanuvchilar</b>\n\nJami: {total}\nKutayotgan: {pending}",
            parse_mode='HTML'
        )
        return

    if data == "cmd_orders":
        total, new, _, _ = await get_orders_stats()
        await query.edit_message_text(
            f"🛍 <b>Buyurtmalar</b>\n\nJami: {total}\nYangi: {new}",
            parse_mode='HTML'
        )
        return

    if data == "cmd_pending":
        pending_users = await get_pending_users_list()
        await query.edit_message_text(
            f"⏳ <b>Kutayotganlar: {len(pending_users)} ta</b>\n\n/pending buyrug'ini yuboring.",
            parse_mode='HTML'
        )
        return

    if data == "cmd_stats":
        users_cnt, _, prod_cnt, orders_cnt, _, _, _ = await get_full_stats()
        text = (
            f"📊 <b>Qisqa statistika</b>\n\n"
            f"👥 Foydalanuvchilar: {users_cnt}\n"
            f"📦 Mahsulotlar: {prod_cnt}\n"
            f"🛍 Buyurtmalar: {orders_cnt}\n"
        )
        await query.edit_message_text(text, parse_mode='HTML')
        return

    if '_user_' in data:
        parts = data.split('_user_')
        action = parts[0]
        try:
            user_id = int(parts[1])
        except (ValueError, IndexError):
            await query.edit_message_text("❌ Xato: noto'g'ri foydalanuvchi ID.")
            return

        res_text, err = await process_user_status_change(user_id, action)
        if err:
            await query.edit_message_text(err)
        else:
            await query.edit_message_text(res_text, parse_mode='HTML')


# =============================================
# BOT APPLICATION
# =============================================

def create_application():
    """Create and configure the bot application."""
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN is not set in .env")

    app = Application.builder().token(token).build()

    # Command Handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("users", users_command))
    app.add_handler(CommandHandler("orders", orders_command))
    app.add_handler(CommandHandler("pending", pending_command))
    app.add_handler(CommandHandler("stats", stats_command))
    
    # Callback Query Handler
    app.add_handler(CallbackQueryHandler(button_callback))

    # Message Handler for AI (Barcha buyruqlardan keyin turishi shart)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, ai_message_handler))

    return app


def run_polling():
    """Run bot in polling mode (development)."""
    app = create_application()
    logger.info("Starting Telegram bot in polling mode...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)