from django.db import models
from django.contrib.auth.models import User
from django.core.serializers.json import DjangoJSONEncoder
import uuid

class Bot(models.Model):
    BOT_TYPES = [
        ('telegram', 'Telegram Bot'),
        ('web', 'Web Chat Bot'),
        ('api', 'API Bot'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    bot_type = models.CharField(max_length=20, choices=BOT_TYPES)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bots')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Telegram specific
    telegram_token = models.CharField(max_length=255, blank=True)
    telegram_webhook_url = models.CharField(max_length=500, blank=True)
    
    class Meta:
        db_table = 'bots'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.bot_type})"

class Scenario(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    bot = models.ForeignKey(Bot, on_delete=models.CASCADE, related_name='scenarios')
    is_active = models.BooleanField(default=True)
    initial_step = models.ForeignKey('Step', on_delete=models.SET_NULL, null=True, blank=True, related_name='initial_for_scenarios')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'scenarios'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name

class Step(models.Model):
    STEP_TYPES = [
        ('message', 'Send Message'),
        ('question', 'Ask Question'),
        ('api_call', 'API Call'),
        ('condition', 'Condition'),
        ('gpt_response', 'GPT Response'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, related_name='steps')
    name = models.CharField(max_length=255)
    step_type = models.CharField(max_length=20, choices=STEP_TYPES)
    order = models.IntegerField(default=0)
    
    # Контент шага в JSON формате
    content = models.JSONField(encoder=DjangoJSONEncoder, default=dict)
    
    # Связи между шагами
    next_step = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='previous_steps')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'steps'
        ordering = ['scenario', 'order']
    
    def __str__(self):
        return f"{self.name} ({self.step_type})"

class ScenarioState(models.Model):
    """Состояние в сценарии"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, related_name='states')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # JSON поле для хранения данных состояния
    state_data = models.JSONField(default=dict)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'scenario_states'
        ordering = ['scenario', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.scenario.name})"

class ScenarioTransition(models.Model):
    """Переход между состояниями сценария"""
    TRIGGER_TYPES = [
        ('message', 'Message'),
        ('button', 'Button'),
        ('api', 'API Response'),
        ('condition', 'Condition'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    from_state = models.ForeignKey(ScenarioState, on_delete=models.CASCADE, related_name='outgoing_transitions')
    to_state = models.ForeignKey(ScenarioState, on_delete=models.CASCADE, related_name='incoming_transitions')
    name = models.CharField(max_length=255)
    trigger_type = models.CharField(max_length=20, choices=TRIGGER_TYPES)
    
    # Условия срабатывания перехода
    trigger_condition = models.JSONField(default=dict)
    
    # Действие при переходе
    transition_action = models.JSONField(default=dict)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'scenario_transitions'
        ordering = ['from_state', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.trigger_type})"

class BotSettings(models.Model):
    bot = models.OneToOneField(Bot, on_delete=models.CASCADE, related_name='settings')
    openai_api_key = models.CharField(max_length=255, blank=True)
    openai_model = models.CharField(max_length=100, default='gpt-3.5-turbo')
    max_tokens = models.IntegerField(default=500)
    temperature = models.FloatField(default=0.7)
    system_prompt = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'bot_settings'
    
    def __str__(self):
        return f"Settings for {self.bot.name}"

class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    bot = models.ForeignKey(Bot, on_delete=models.CASCADE, related_name='conversations')
    user_identifier = models.CharField(max_length=255)
    current_step = models.ForeignKey(Step, on_delete=models.SET_NULL, null=True, blank=True)
    current_state = models.ForeignKey(ScenarioState, on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    # Поле для хранения контекста сценария в формате JSON
    context = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'conversations'
        unique_together = ['bot', 'user_identifier']
    
    def __str__(self):
        return f"Conversation with {self.user_identifier} ({self.bot.name})"

class Message(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    content = models.TextField()
    is_bot = models.BooleanField(default=False)
    step = models.ForeignKey(Step, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'messages'
        ordering = ['created_at']
    
    def __str__(self):
        return f"{'Bot' if self.is_bot else 'User'}: {self.content[:50]}"