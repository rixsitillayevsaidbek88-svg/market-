"""
Telegram webhook view (for production deployment).
"""

import json
import logging
from django.http import HttpResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

logger = logging.getLogger('telegram_bot')


@method_decorator(csrf_exempt, name='dispatch')
class WebhookView(View):
    """
    Webhook endpoint for Telegram updates in production.
    Set webhook with:
      https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://yourdomain.com/telegram/webhook/
    """

    def post(self, request):
        try:
            from telegram import Update
            from telegram.ext import Application
            from django.conf import settings
            from .bot import create_application
            import asyncio

            data = json.loads(request.body)
            app = create_application()

            async def process():
                async with app:
                    update = Update.de_json(data, app.bot)
                    await app.process_update(update)

            asyncio.run(process())
        except Exception as e:
            logger.error(f"Webhook error: {e}")
        return HttpResponse('ok')
