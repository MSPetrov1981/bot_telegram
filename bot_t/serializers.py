from rest_framework import serializers
from .models import Bot, Scenario, Step, BotSettings, Conversation, Message, ScenarioState, ScenarioTransition

class StepSerializer(serializers.ModelSerializer):
    """Сериализатор для шагов сценария"""
    class Meta:
        model = Step
        fields = '__all__'

class ScenarioStateSerializer(serializers.ModelSerializer):
    """Сериализатор для состояний сценария"""
    class Meta:
        model = ScenarioState
        fields = '__all__'

class ScenarioTransitionSerializer(serializers.ModelSerializer):
    """Сериализатор для переходов между состояниями сценария"""
    from_state_name = serializers.CharField(source='from_state.name', read_only=True)
    to_state_name = serializers.CharField(source='to_state.name', read_only=True)
    
    class Meta:
        model = ScenarioTransition
        fields = '__all__'

class BotSettingsSerializer(serializers.ModelSerializer):
    """Сериализатор для настроек бота"""
    class Meta:
        model = BotSettings
        fields = '__all__'
        read_only_fields = ('bot',)

class ScenarioSerializer(serializers.ModelSerializer):
    """Сериализатор для сценариев"""
    steps = StepSerializer(many=True, read_only=True)
    states = ScenarioStateSerializer(many=True, read_only=True)
    transitions = ScenarioTransitionSerializer(many=True, read_only=True)
    
    class Meta:
        model = Scenario
        fields = '__all__'

class MessageSerializer(serializers.ModelSerializer):
    """Сериализатор для сообщений"""
    class Meta:
        model = Message
        fields = '__all__'

class ConversationSerializer(serializers.ModelSerializer):
    """Сериализатор для диалогов"""
    messages = MessageSerializer(many=True, read_only=True)
    current_step_name = serializers.CharField(source='current_step.name', read_only=True)
    current_state_name = serializers.CharField(source='current_state.name', read_only=True)
    
    class Meta:
        model = Conversation
        fields = '__all__'

class BotSerializer(serializers.ModelSerializer):
    """Сериализатор для ботов"""
    scenarios = ScenarioSerializer(many=True, read_only=True)
    settings = BotSettingsSerializer(read_only=True)
    
    class Meta:
        model = Bot
        fields = '__all__'
        read_only_fields = ('owner', 'created_at', 'updated_at')

# Сериализаторы для экспорта/импорта сценариев в JSON
class ScenarioExportSerializer(serializers.ModelSerializer):
    """Сериализатор для экспорта сценариев в JSON формат"""
    steps = StepSerializer(many=True)
    states = ScenarioStateSerializer(many=True)
    transitions = ScenarioTransitionSerializer(many=True)
    
    class Meta:
        model = Scenario
        fields = ['id', 'name', 'description', 'is_active', 'steps', 'states', 'transitions']
    
    def to_representation(self, instance):
        """Переопределяем для красивого JSON экспорта"""
        data = super().to_representation(instance)
        # Убираем ID для чистого экспорта
        data.pop('id', None)
        return data

class ScenarioImportSerializer(serializers.Serializer):
    """Сериализатор для импорта сценариев из JSON"""
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(default=True)
    steps = StepSerializer(many=True, required=False)
    states = ScenarioStateSerializer(many=True, required=False)
    transitions = ScenarioTransitionSerializer(many=True, required=False)
    
    def create(self, validated_data):
        """Создание сценария из импортированных данных"""
        steps_data = validated_data.pop('steps', [])
        states_data = validated_data.pop('states', [])
        transitions_data = validated_data.pop('transitions', [])
        
        # Создаем сценарий
        scenario = Scenario.objects.create(**validated_data)
        
        # Создаем шаги
        for step_data in steps_data:
            Step.objects.create(scenario=scenario, **step_data)
        
        # Создаем состояния
        state_mapping = {}
        for state_data in states_data:
            state = ScenarioState.objects.create(scenario=scenario, **state_data)
            state_mapping[state_data.get('name', '')] = state
        
        # Создаем переходы
        for transition_data in transitions_data:
            from_state_name = transition_data.pop('from_state_name', '')
            to_state_name = transition_data.pop('to_state_name', '')
            
            from_state = state_mapping.get(from_state_name)
            to_state = state_mapping.get(to_state_name)
            
            if from_state and to_state:
                ScenarioTransition.objects.create(
                    from_state=from_state,
                    to_state=to_state,
                    **transition_data
                )
        
        return scenario