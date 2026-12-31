from rest_framework import serializers
import uuid

from core.channel_integration.infrastructure.models import ChannelModel


class ChannelConfigurationSerializer(serializers.Serializer):
    """
    Serializer for the configuration JSON object.
    This makes the field writable in the main serializer.
    """
    api_key = serializers.CharField(max_length=255, required=True)
    api_secret = serializers.CharField(max_length=255, required=True)
    # Add other potential configuration fields here if needed in the future
    credentials = serializers.JSONField(required=False)


class ChannelSerializer(serializers.ModelSerializer):
    configuration = ChannelConfigurationSerializer()

    class Meta:
        model = ChannelModel
        fields = ['id', 'tenant_id', 'type', 'configuration', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_tenant_id(self, value):
        # En un futuro, este valor debería venir del usuario autenticado (request.user.tenant_id)
        # Por ahora, lo aceptamos pero podríamos añadir validación para asegurar que el tenant existe.
        return value

class ConnectChannelSerializer(serializers.Serializer):
    tenant_id = serializers.UUIDField()
    channel_type = serializers.ChoiceField(choices=["email"])
    api_key = serializers.CharField()
    api_secret = serializers.CharField()

class IdentifyCustomerSerializer(serializers.Serializer):
    tenant_id = serializers.UUIDField()
    name = serializers.CharField(max_length=255)
    contact_value = serializers.CharField(max_length=255)

class ChannelResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    tenant_id = serializers.UUIDField()
    type = serializers.CharField()
    is_active = serializers.BooleanField()

class CustomerResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    tenant_id = serializers.UUIDField()
    name = serializers.CharField()
    contact_info = serializers.ListField(child=serializers.CharField())
