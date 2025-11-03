"""
URL configuration for telegram_bot project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.decorators import api_view
from rest_framework.response import Response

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

urlpatterns = [
    path('', api_root, name='api-root'),
    path('admin/', admin.site.urls),
    path('', include('bot_t.urls')),
]