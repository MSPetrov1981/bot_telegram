import json
import logging
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from django.shortcuts import get_object_or_404
from .models import Bot, Conversation, Message, Step
from .services import GPTService, TelegramService, ScenarioProcessor

logger = logging.getLogger(__name__)

@method_decorator(csrf_exempt, name='dispatch')
class TelegramWebhookView(View):
    """Обработчик вебхуков от Telegram"""
    
    def post(self, request, bot_id):
        try:
            bot = get_object_or_404(Bot, id=bot_id, bot_type='telegram', is_active=True)
            update = json.loads(request.body.decode('utf-8'))
            
            # Обрабатываем разные типы updates
            if 'message' in update:
                self._handle_message(bot, update['message'])
            elif 'callback_query' in update:
                self._handle_callback_query(bot, update['callback_query'])
                
            return HttpResponse('OK')
            
        except Exception as e:
            logger.error(f"Error in Telegram webhook: {e}")
            return HttpResponse('Error', status=500)
    
    def _handle_message(self, bot: Bot, message_data: dict):
        """Обработка входящих сообщений"""
        chat_id = message_data['chat']['id']
        text = message_data.get('text', '').strip()
        
        if not text:
            return
        
        # Получаем или создаем диалог
        conversation, created = Conversation.objects.get_or_create(
            bot=bot,
            user_identifier=str(chat_id),
            defaults={'is_active': True}
        )
        
        # Сохраняем сообщение пользователя
        user_message = Message.objects.create(
            conversation=conversation,
            content=text,
            is_bot=False
        )
        
        # Обрабатываем сообщение
        response_text, keyboard = self._process_user_input(bot, conversation, text)
        
        # Сохраняем ответ бота
        Message.objects.create(
            conversation=conversation,
            content=response_text,
            is_bot=True
        )
        
        # Отправляем ответ в Telegram
        TelegramService.send_message(
            bot.telegram_token,
            chat_id,
            response_text,
            reply_markup=keyboard
        )
    
    def _handle_callback_query(self, bot: Bot, callback_query: dict):
        """Обработка callback-запросов от inline-кнопок"""
        chat_id = callback_query['message']['chat']['id']
        data = callback_query['data']
        
        conversation = Conversation.objects.filter(
            bot=bot,
            user_identifier=str(chat_id)
        ).first()
        
        if conversation:
            # Обрабатываем как обычное сообщение
            self._handle_message(bot, {
                'chat': {'id': chat_id},
                'text': data
            })
    
    def _process_user_input(self, bot: Bot, conversation: Conversation, user_input: str):
        """Обработка пользовательского ввода"""
        # Если есть активный сценарий и текущий шаг
        if conversation.current_step:
            return self._process_scenario(bot, conversation, user_input)
        else:
            # Используем GPT для генерации ответа
            gpt_service = GPTService()
            response_text = gpt_service.generate_response(bot, conversation, user_input)
            return response_text, None
    
    def _process_scenario(self, bot: Bot, conversation: Conversation, user_input: str):
        """Обработка ввода в контексте сценария"""
        current_step = conversation.current_step
        context = conversation.context or {}
        
        # Обрабатываем текущий шаг
        step_result = ScenarioProcessor.process_step(current_step, user_input, context)
        
        # Обновляем контекст
        if step_result['context_updates']:
            context.update(step_result['context_updates'])
            conversation.context = context
            conversation.save()
        
        # Определяем следующий шаг
        next_step = None
        if step_result.get('next_step_id'):
            next_step = Step.objects.filter(id=step_result['next_step_id']).first()
        elif step_result.get('next_step'):
            next_step = step_result['next_step']
        
        # Обновляем текущий шаг в диалоге
        conversation.current_step = next_step
        conversation.save()
        
        # Формируем клавиатуру, если есть варианты ответов
        keyboard = None
        if 'keyboard_options' in step_result:
            keyboard = {
                'inline_keyboard': [[
                    {'text': option, 'callback_data': option} 
                    for option in step_result['keyboard_options']
                ]]
            }
        
        return step_result['response'], keyboard

@method_decorator(csrf_exempt, name='dispatch')
class TelegramWebhookSetupView(View):
    """Управление вебхуками Telegram"""
    
    def post(self, request, bot_id):
        bot = get_object_or_404(Bot, id=bot_id, bot_type='telegram')
        
        data = json.loads(request.body)
        action = data.get('action')
        webhook_url = data.get('webhook_url')
        
        if action == 'set':
            result = TelegramService.set_webhook(bot.telegram_token, webhook_url)
        elif action == 'delete':
            result = TelegramService.delete_webhook(bot.telegram_token)
        elif action == 'info':
            result = TelegramService.get_webhook_info(bot.telegram_token)
        else:
            return JsonResponse({'error': 'Invalid action'}, status=400)
        
        return JsonResponse(result)