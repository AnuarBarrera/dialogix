from rest_framework import serializers
from core.routing_escalation.infrastructure.models import EscalationRuleModel, EscalationLogModel, EscalationCaseModel

class EscalationRuleSerializer(serializers.ModelSerializer):
    tenant_id = serializers.UUIDField(required=False)  # Make tenant_id optional
    
    class Meta:
        model = EscalationRuleModel
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        # Convertir el JSON de condiciones a un formato más legible
        if 'conditions' in representation and isinstance(representation['conditions'], dict):
            representation['conditions'] = representation['conditions']
        return representation
    
    def create(self, validated_data):
        # Ensure tenant_id is set from authenticated user
        if 'tenant_id' not in validated_data:
            request = self.context.get('request')
            if request and hasattr(request, 'user') and request.user.is_authenticated:
                if hasattr(request.user, 'tenant') and request.user.tenant:
                    validated_data['tenant_id'] = request.user.tenant.id
        
        return super().create(validated_data)

class EscalationLogSerializer(serializers.ModelSerializer):
    tenant_id = serializers.UUIDField(required=False)  # Make tenant_id optional
    
    class Meta:
        model = EscalationLogModel
        fields = '__all__'
        read_only_fields = ('id', 'timestamp')

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        # Convertir el JSON de detalles a un formato más legible
        if 'details' in representation and isinstance(representation['details'], dict):
            representation['details'] = representation['details']
        return representation
    
    def create(self, validated_data):
        # Ensure tenant_id is set from authenticated user
        if 'tenant_id' not in validated_data:
            request = self.context.get('request')
            if request and hasattr(request, 'user') and request.user.is_authenticated:
                if hasattr(request.user, 'tenant') and request.user.tenant:
                    validated_data['tenant_id'] = request.user.tenant.id
        
        return super().create(validated_data)

class EscalationCaseSerializer(serializers.ModelSerializer):
    tenant_id = serializers.UUIDField(required=False)  # Make tenant_id optional since it's set automatically
    
    class Meta:
        model = EscalationCaseModel
        fields = '__all__'
        read_only_fields = ('id', 'created_at')
    
    def create(self, validated_data):
        # tenant_id is set by TenantQuerySetMixin.perform_create, but let's ensure it's here
        if 'tenant_id' not in validated_data:
            request = self.context.get('request')
            if request and hasattr(request, 'user') and request.user.is_authenticated:
                if hasattr(request.user, 'tenant') and request.user.tenant:
                    validated_data['tenant_id'] = request.user.tenant.id
        
        return super().create(validated_data)