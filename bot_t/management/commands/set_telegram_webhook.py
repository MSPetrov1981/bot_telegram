from django.core.management.base import BaseCommand
from bot_t.models import Bot
from bot_t.services import TelegramService

class Command(BaseCommand):
    help = 'Set webhook for Telegram bots'

    def add_arguments(self, parser):
        parser.add_argument('--bot_id', type=str, help='Bot ID')
        parser.add_argument('--url', type=str, help='Webhook URL')

    def handle(self, *args, **options):
        bot_id = options['bot_id']
        url = options['url']

        if bot_id and url:
            bot = Bot.objects.get(id=bot_id)
            result = TelegramService.set_webhook(bot.telegram_token, url)
            self.stdout.write(self.style.SUCCESS(f'Webhook set: {result}'))
        else:
            self.stdout.write(self.style.ERROR('Please provide bot_id and url'))