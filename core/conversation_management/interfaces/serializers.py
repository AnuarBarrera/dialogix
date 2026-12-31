from rest_framework import serializers

class MessageSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    content = serializers.CharField()
    sender = serializers.CharField()
    timestamp = serializers.DateTimeField(read_only=True)

class ConversationSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    tenant_id = serializers.UUIDField()
    user_id = serializers.CharField()
    channel_id = serializers.UUIDField()
    state = serializers.CharField(read_only=True)
    messages = MessageSerializer(many=True, read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

class StartConversationSerializer(serializers.Serializer):
    tenant_id = serializers.UUIDField()
    user_id = serializers.CharField()
    channel_id = serializers.UUIDField()
    initial_message = serializers.CharField()

class AddMessageSerializer(serializers.Serializer):
    content = serializers.CharField()
    sender = serializers.CharField()