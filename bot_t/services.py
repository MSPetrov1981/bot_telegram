import openai
import requests
import json
from django.conf import settings
from django.core.cache import cache
from .models import Bot, Conversation, Message, Step
from typing import Dict, List, Optional

class GPTService:
    def __init__(self):
        self.client = None
    
    def _get_client(self, api_key: str):
        """Получение клиента OpenAI с кешированием"""
        if not self.client:
            self.client = openai.OpenAI(api_key=api_key)
        return self.client
    
    def generate_response(self, bot: Bot, conversation: Conversation, user_message: str, context: Dict = None) -> str:
        try:
            bot_settings = bot.settings
            api_key = bot_settings.openai_api_key or getattr(settings, 'OPENAI_API_KEY', '')
            
            if not api_key:
                return "Ошибка: API ключ не настроен"
            
            client = self._get_client(api_key)
            
            # Получаем историю сообщений с учетом лимита токенов
            messages = self._build_message_history(conversation, user_message, bot_settings, context)
            
            # Проверяем лимит токенов
            if not self._check_token_limit(messages, bot_settings.max_tokens):
                return "Превышен лимит токенов в истории диалога. Пожалуйста, начните новый диалог."
            
            response = client.chat.completions.create(
                model=bot_settings.openai_model,
                messages=messages,
                max_tokens=bot_settings.max_tokens,
                temperature=bot_settings.temperature,
                top_p=0.9,
                frequency_penalty=0.1,
                presence_penalty=0.1
            )
            
            # Логируем использование токенов
            self._log_token_usage(bot, response.usage.total_tokens)
            
            return response.choices[0].message.content
            
        except openai.AuthenticationError:
            return "Ошибка аутентификации: проверьте API ключ OpenAI"
        except openai.RateLimitError:
            return "Превышен лимит запросов к OpenAI. Пожалуйста, попробуйте позже."
        except openai.APIConnectionError:
            return "Ошибка соединения с OpenAI. Проверьте интернет-соединение."
        except Exception as e:
            return f"Ошибка при обработке запроса: {str(e)}"
    
    def _build_message_history(self, conversation: Conversation, user_message: str, bot_settings, context: Dict = None) -> List[Dict]:
        """Построение истории сообщений с учетом контекста"""
        messages = []
        
        # Системный промпт
        system_prompt = bot_settings.system_prompt or "You are a helpful assistant."
        if context and 'scenario_context' in context:
            system_prompt += f"\n\nКонтекст сценария: {context['scenario_context']}"
        
        messages.append({"role": "system", "content": system_prompt})
        
        # История диалога (последние 8 сообщений для экономии токенов)
        previous_messages = conversation.messages.all().order_by('-created_at')[:8]
        previous_messages = list(reversed(previous_messages))  # Восстанавливаем порядок
        
        for msg in previous_messages:
            role = "assistant" if msg.is_bot else "user"
            messages.append({"role": role, "content": msg.content})
        
        # Текущее сообщение пользователя
        messages.append({"role": "user", "content": user_message})
        
        return messages
    
    def _check_token_limit(self, messages: List[Dict], max_tokens: int) -> bool:
        """Простая проверка лимита токенов"""
        # Эмпирическая оценка: ~4 токена на слово в английском, ~2 токена на символ в русском
        total_chars = sum(len(msg['content']) for msg in messages)
        estimated_tokens = total_chars // 2  # Консервативная оценка
        
        return estimated_tokens + max_tokens <= 4000  # Лимит для gpt-3.5-turbo
    
    def _log_token_usage(self, bot: Bot, tokens: int):
        """Логирование использования токенов"""
        cache_key = f"token_usage_{bot.id}"
        daily_usage = cache.get(cache_key, 0)
        cache.set(cache_key, daily_usage + tokens, timeout=86400)  # 24 часа

class TelegramService:
    @staticmethod
    def send_message(token: str, chat_id: str, text: str, reply_markup: Dict = None) -> dict:
        """Отправка сообщения через Telegram Bot API"""
        try:
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            data = {
                'chat_id': chat_id,
                'text': text,
                'parse_mode': 'HTML'
            }
            
            if reply_markup:
                data['reply_markup'] = json.dumps(reply_markup)
            
            response = requests.post(url, data=data, timeout=10)
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка отправки сообщения в Telegram: {e}")
            return {'ok': False, 'error': str(e)}
    
    @staticmethod
    def set_webhook(token: str, webhook_url: str) -> dict:
        """Установка вебхука для Telegram бота"""
        try:
            url = f"https://api.telegram.org/bot{token}/setWebhook"
            data = {'url': webhook_url}
            response = requests.post(url, data=data, timeout=10)
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка установки вебхука: {e}")
            return {'ok': False, 'error': str(e)}
    
    @staticmethod
    def delete_webhook(token: str) -> dict:
        """Удаление вебхука для Telegram бота"""
        try:
            url = f"https://api.telegram.org/bot{token}/deleteWebhook"
            response = requests.post(url, timeout=10)
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка удаления вебхука: {e}")
            return {'ok': False, 'error': str(e)}
    
    @staticmethod
    def get_webhook_info(token: str) -> dict:
        """Получение информации о текущем вебхуке"""
        try:
            url = f"https://api.telegram.org/bot{token}/getWebhookInfo"
            response = requests.get(url, timeout=10)
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка получения информации о вебхуке: {e}")
            return {'ok': False, 'error': str(e)}

class ScenarioProcessor:
    """Обработчик сценариев взаимодействия"""
    
    @staticmethod
    def process_step(step: Step, user_input: str = None, context: Dict = None) -> Dict:
        """Обработка одного шага сценария"""
        step_content = step.content
        step_type = step.step_type
        
        result = {
            'response': '',
            'next_step': None,
            'context_updates': {},
            'completed': False
        }
        
        if step_type == 'message':
            result['response'] = step_content.get('text', '')
            result['next_step'] = step.next_step
            
        elif step_type == 'question':
            result['response'] = step_content.get('question', '')
            # Для вопросов можно добавить клавиатуру с вариантами ответов
            if 'options' in step_content:
                result['keyboard_options'] = step_content['options']
            
        elif step_type == 'condition':
            result = ScenarioProcessor._process_condition(step_content, user_input, context)
            
        elif step_type == 'api_call':
            result = ScenarioProcessor._process_api_call(step_content, context)
            
        elif step_type == 'gpt_response':
            # Используем GPT для генерации ответа на основе контекста сценария
            gpt_context = {
                'scenario_context': step_content.get('context_prompt', ''),
                'user_input': user_input
            }
            # Здесь нужно передать бота и диалог, но в данном контексте их нет
            result['response'] = "[GPT Response Placeholder]"
            result['next_step'] = step.next_step
            
        return result
    
    @staticmethod
    def _process_condition(step_content: Dict, user_input: str, context: Dict) -> Dict:
        """Обработка условного шага"""
        condition_type = step_content.get('condition_type', 'text_match')
        transitions = step_content.get('transitions', [])
        
        for transition in transitions:
            if condition_type == 'text_match' and user_input == transition.get('value'):
                return {
                    'response': transition.get('response', ''),
                    'next_step_id': transition.get('next_step_id'),
                    'context_updates': transition.get('context_updates', {})
                }
        
        # Возвращаем переход по умолчанию
        default_transition = step_content.get('default_transition', {})
        return {
            'response': default_transition.get('response', ''),
            'next_step_id': default_transition.get('next_step_id'),
            'context_updates': default_transition.get('context_updates', {})
        }
    
    @staticmethod
    def _process_api_call(step_content: Dict, context: Dict) -> Dict:
        """Обработка шага с API вызовом"""
        # Здесь можно реализовать вызов внешнего API
        # Например, получение данных о погоде, курсах валют и т.д.
        api_url = step_content.get('api_url', '')
        method = step_content.get('method', 'GET')
        
        try:
            if method == 'GET':
                response = requests.get(api_url, timeout=10)
            else:
                response = requests.post(api_url, data=step_content.get('data', {}), timeout=10)
            
            response_data = response.json()
            
            # Форматирование ответа на основе шаблона
            template = step_content.get('response_template', '{data}')
            formatted_response = template.format(data=response_data)
            
            return {
                'response': formatted_response,
                'next_step_id': step_content.get('next_step_id'),
                'context_updates': {'api_response': response_data}
            }
        except Exception as e:
            return {
                'response': f"Ошибка при вызове API: {str(e)}",
                'next_step_id': step_content.get('error_step_id'),
                'context_updates': {}
            }