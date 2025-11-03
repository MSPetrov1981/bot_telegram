from django.contrib import admin
from .models import Bot, Scenario, Step, BotSettings, Conversation, Message, ScenarioState, ScenarioTransition

# Inline модели для админки
class StepInline(admin.StackedInline):
    model = Step
    extra = 1
    fields = ['name', 'step_type', 'order', 'content', 'next_step']

class ScenarioStateInline(admin.StackedInline):
    model = ScenarioState
    extra = 1
    fields = ['name', 'description', 'state_data']

class ScenarioTransitionInline(admin.StackedInline):
    model = ScenarioTransition
    extra = 1
    fields = ['name', 'from_state', 'to_state', 'trigger_type', 'trigger_condition', 'transition_action']

class BotSettingsInline(admin.StackedInline):
    model = BotSettings
    extra = 1
    fields = ['openai_api_key', 'openai_model', 'max_tokens', 'temperature', 'system_prompt']

class MessageInline(admin.TabularInline):
    model = Message
    extra = 1
    fields = ['content', 'is_bot', 'step', 'created_at']
    readonly_fields = ['created_at']

# Основные админ-классы
@admin.register(Bot)
class BotAdmin(admin.ModelAdmin):
    list_display = ['name', 'bot_type', 'owner', 'is_active', 'created_at']
    list_filter = ['bot_type', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    inlines = [BotSettingsInline]
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(owner=request.user)

@admin.register(Scenario)
class ScenarioAdmin(admin.ModelAdmin):
    list_display = ['name', 'bot', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'bot']
    search_fields = ['name', 'description']
    inlines = [StepInline, ScenarioStateInline]  # Убрали ScenarioTransitionInline
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(bot__owner=request.user)

@admin.register(Step)
class StepAdmin(admin.ModelAdmin):
    list_display = ['name', 'scenario', 'step_type', 'order', 'created_at']
    list_filter = ['step_type', 'created_at', 'scenario']
    search_fields = ['name', 'content']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(scenario__bot__owner=request.user)

@admin.register(ScenarioState)
class ScenarioStateAdmin(admin.ModelAdmin):
    list_display = ['name', 'scenario', 'created_at']
    list_filter = ['created_at', 'scenario']
    search_fields = ['name', 'description']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(scenario__bot__owner=request.user)

@admin.register(ScenarioTransition)
class ScenarioTransitionAdmin(admin.ModelAdmin):
    list_display = ['name', 'from_state', 'to_state', 'trigger_type', 'created_at']
    list_filter = ['trigger_type', 'created_at']
    search_fields = ['name']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(from_state__scenario__bot__owner=request.user)

@admin.register(BotSettings)
class BotSettingsAdmin(admin.ModelAdmin):
    list_display = ['bot', 'openai_model', 'max_tokens', 'temperature', 'created_at']
    search_fields = ['bot__name']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(bot__owner=request.user)

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ['bot', 'user_identifier', 'is_active', 'current_step', 'current_state', 'created_at']
    list_filter = ['is_active', 'created_at', 'bot']
    search_fields = ['user_identifier', 'bot__name']
    inlines = [MessageInline]
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(bot__owner=request.user)

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['conversation', 'content_preview', 'is_bot', 'step', 'created_at']
    list_filter = ['is_bot', 'created_at']
    search_fields = ['content', 'conversation__user_identifier']
    readonly_fields = ['created_at']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(conversation__bot__owner=request.user)

# Дополнительные настройки админ-панели
admin.site.site_header = "Bot Constructor Administration"
admin.site.site_title = "Bot Constructor Admin"
admin.site.index_title = "Welcome to Bot Constructor Admin"