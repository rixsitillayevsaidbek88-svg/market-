"""
Management command: python manage.py run_bot
Starts Telegram bot in polling mode (development use).
"""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Telegram botni polling rejimida ishga tushirish (development uchun)"

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Telegram bot ishga tushmoqda..."))
        try:
            from telegram_bot.bot import run_polling
            run_polling()
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("Bot to'xtatildi."))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Xato: {e}"))
