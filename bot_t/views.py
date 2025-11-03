from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.http import JsonResponse
from django.utils import timezone
from django.db import connection
from django.core.cache import cache
from django.shortcuts import render

from .models import Bot, Scenario, Step, BotSettings, Conversation, Message, ScenarioState, ScenarioTransition
from .serializers import (
    BotSerializer, ScenarioSerializer, StepSerializer, 
    BotSettingsSerializer, ConversationSerializer, MessageSerializer,
    ScenarioStateSerializer, ScenarioTransitionSerializer,
    ScenarioExportSerializer, ScenarioImportSerializer
)

# Временные заглушки для сервисов (если файл services.py еще не создан)
class GPTService:
    @staticmethod
    def generate_response(bot, conversation, message):
        return f"Тестовый ответ на: {message}"

class TelegramService:
    @staticmethod
    def send_message(token, chat_id, text):
        print(f"Telegram отправка: {text}")
        return {'ok': True}
    
    @staticmethod
    def set_webhook(token, webhook_url):
        return {'ok': True}

# API Root View
@api_view(['GET'])
def api_root(request):
    """Корневой эндпоинт API с информацией о доступных методах"""
    base_url = request.build_absolute_uri('/')
    
    endpoints = {
        'bots': {
            'url': f'{base_url}api/bots/',
            'methods': ['GET', 'POST'],
            'description': 'CRUD операции для ботов',
            'required_auth': True
        },
        'scenarios': {
            'url': f'{base_url}api/scenarios/',
            'methods': ['GET', 'POST'],
            'description': 'CRUD операции для сценариев',
            'required_auth': True
        },
        'steps': {
            'url': f'{base_url}api/steps/',
            'methods': ['GET', 'POST'],
            'description': 'CRUD операции для шагов сценариев',
            'required_auth': True
        },
        'scenario_states': {
            'url': f'{base_url}api/scenario-states/',
            'methods': ['GET', 'POST'],
            'description': 'CRUD операции для состояний сценариев',
            'required_auth': True
        },
        'scenario_transitions': {
            'url': f'{base_url}api/scenario-transitions/',
            'methods': ['GET', 'POST'],
            'description': 'CRUD операции для переходов между состояниями',
            'required_auth': True
        },
        'conversations': {
            'url': f'{base_url}api/conversations/',
            'methods': ['GET', 'POST'],
            'description': 'CRUD операции для диалогов',
            'required_auth': True
        },
        'messages': {
            'url': f'{base_url}api/messages/',
            'methods': ['GET', 'POST'],
            'description': 'CRUD операции для сообщений',
            'required_auth': True
        },
        'admin': {
            'url': f'{base_url}admin/',
            'methods': ['GET', 'POST'],
            'description': 'Административная панель Django',
            'required_auth': True
        },
        'telegram_webhook_setup': {
            'url': f'{base_url}api/telegram/{{bot_id}}/webhook-setup/',
            'methods': ['POST'],
            'description': 'Настройка вебхуков для Telegram ботов',
            'required_auth': True
        }
    }
    
    response_data = {
        'message': '🤖 Bot Constructor API',
        'version': '1.0.0',
        'description': 'API для создания и управления чат-ботами с интеграцией GPT и Telegram',
        'documentation': 'Для доступа к API требуется аутентификация. Используйте админ-панель для создания пользователей.',
        'endpoints': endpoints,
        'features': [
            'CRUD операции для ботов, сценариев и шагов',
            'Интеграция с OpenAI GPT API',
            'Telegram боты с вебхуками',
            'Сложные сценарии с состояниями и переходами',
            'Управление диалогами и сообщениями'
        ],
        'authentication': {
            'session': 'Используйте логин/пароль через админ-панель',
            'api': 'Для программного доступа используйте SessionAuthentication или BasicAuthentication'
        }
    }
    
    return Response(response_data)

@api_view(['GET'])
def api_status(request):
    """Проверка статуса API и подключений"""
    status_data = {
        'api': 'operational',
        'database': 'checking',
        'cache': 'checking',
        'timestamp': timezone.now().isoformat()
    }
    
    # Проверяем подключение к базе данных
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        status_data['database'] = 'operational'
    except Exception as e:
        status_data['database'] = f'error: {str(e)}'
    
    # Проверяем кеш
    try:
        cache.set('health_check', 'ok', 5)
        if cache.get('health_check') == 'ok':
            status_data['cache'] = 'operational'
        else:
            status_data['cache'] = 'error'
    except Exception as e:
        status_data['cache'] = f'error: {str(e)}'
    
    return Response(status_data)

def api_documentation(request):
    """HTML документация API"""
    context = {
        'title': 'Bot Constructor API Documentation',
        'endpoints': [
            {
                'name': 'Боты',
                'url': '/api/bots/',
                'methods': 'GET, POST, PUT, DELETE',
                'description': 'Управление ботами'
            },
            {
                'name': 'Сценарии',
                'url': '/api/scenarios/',
                'methods': 'GET, POST, PUT, DELETE',
                'description': 'Управление сценариями'
            },
            {
                'name': 'Шаги сценариев',
                'url': '/api/steps/',
                'methods': 'GET, POST, PUT, DELETE',
                'description': 'Управление шагами сценариев'
            },
            {
                'name': 'Состояния сценариев',
                'url': '/api/scenario-states/',
                'methods': 'GET, POST, PUT, DELETE',
                'description': 'Управление состояниями сценариев'
            },
            {
                'name': 'Переходы сценариев',
                'url': '/api/scenario-transitions/',
                'methods': 'GET, POST, PUT, DELETE',
                'description': 'Управление переходами между состояниями'
            },
            {
                'name': 'Диалоги',
                'url': '/api/conversations/',
                'methods': 'GET, POST, PUT, DELETE',
                'description': 'Управление диалогами'
            },
            {
                'name': 'Сообщения',
                'url': '/api/messages/',
                'methods': 'GET, POST, PUT, DELETE',
                'description': 'Управление сообщениями'
            },
        ]
    }
    return render(request, 'api_documentation.html', context)

# ViewSets
class BotViewSet(viewsets.ModelViewSet):
    serializer_class = BotSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['bot_type', 'is_active']
    queryset = Bot.objects.all()
    
    def get_queryset(self):
        return Bot.objects.filter(owner=self.request.user)
    
    def perform_create(self, serializer):
        bot = serializer.save(owner=self.request.user)
        BotSettings.objects.create(bot=bot)

class ScenarioViewSet(viewsets.ModelViewSet):
    serializer_class = ScenarioSerializer
    queryset = Scenario.objects.all()
    
    def get_queryset(self):
        return Scenario.objects.filter(bot__owner=self.request.user)
    
    @action(detail=True, methods=['get'])
    def steps(self, request, pk=None):
        """Получение шагов сценария"""
        scenario = self.get_object()
        steps = scenario.steps.all()
        serializer = StepSerializer(steps, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        """Экспорт сценария в JSON"""
        scenario = self.get_object()
        serializer = ScenarioExportSerializer(scenario)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def import_scenario(self, request):
        """Импорт сценария из JSON"""
        serializer = ScenarioImportSerializer(data=request.data)
        if serializer.is_valid():
            scenario = serializer.save()
            return Response(ScenarioSerializer(scenario).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class StepViewSet(viewsets.ModelViewSet):
    serializer_class = StepSerializer
    queryset = Step.objects.all()
    
    def get_queryset(self):
        return Step.objects.filter(scenario__bot__owner=self.request.user)

class ScenarioStateViewSet(viewsets.ModelViewSet):
    serializer_class = ScenarioStateSerializer
    queryset = ScenarioState.objects.all()
    
    def get_queryset(self):
        return ScenarioState.objects.filter(scenario__bot__owner=self.request.user)

class ScenarioTransitionViewSet(viewsets.ModelViewSet):
    serializer_class = ScenarioTransitionSerializer
    queryset = ScenarioTransition.objects.all()
    
    def get_queryset(self):
        return ScenarioTransition.objects.filter(from_state__scenario__bot__owner=self.request.user)

class BotSettingsViewSet(viewsets.ModelViewSet):
    serializer_class = BotSettingsSerializer
    queryset = BotSettings.objects.all()
    
    def get_queryset(self):
        return BotSettings.objects.filter(bot__owner=self.request.user)

class ConversationViewSet(viewsets.ModelViewSet):
    serializer_class = ConversationSerializer
    queryset = Conversation.objects.all()
    
    def get_queryset(self):
        return Conversation.objects.filter(bot__owner=self.request.user)

class MessageViewSet(viewsets.ModelViewSet):
    serializer_class = MessageSerializer
    queryset = Message.objects.all()
    
    def get_queryset(self):
        return Message.objects.filter(conversation__bot__owner=self.request.user)