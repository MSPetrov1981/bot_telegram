from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    BotViewSet, ScenarioViewSet, StepViewSet, 
    BotSettingsViewSet, ConversationViewSet, MessageViewSet,
    ScenarioStateViewSet, ScenarioTransitionViewSet,
    api_root, api_status, api_documentation
)
from .telegram_views import TelegramWebhookView, TelegramWebhookSetupView

router = DefaultRouter()
router.register(r'bots', BotViewSet, basename='bots')
router.register(r'scenarios', ScenarioViewSet, basename='scenarios')
router.register(r'steps', StepViewSet, basename='steps')
router.register(r'scenario-states', ScenarioStateViewSet, basename='scenariostates')
router.register(r'scenario-transitions', ScenarioTransitionViewSet, basename='scenariotransitions')
router.register(r'settings', BotSettingsViewSet, basename='botsettings')
router.register(r'conversations', ConversationViewSet, basename='conversations')
router.register(r'messages', MessageViewSet, basename='messages')

urlpatterns = [
    path('', api_root, name='api-root'),
    path('status/', api_status, name='api-status'),
    path('docs/', api_documentation, name='api-docs'),
    path('api/', include(router.urls)),
    
    # Telegram webhook endpoints
    path('api/telegram/<uuid:bot_id>/webhook/', TelegramWebhookView.as_view(), name='telegram_webhook'),
    path('api/telegram/<uuid:bot_id>/webhook-setup/', TelegramWebhookSetupView.as_view(), name='telegram_webhook_setup'),
]