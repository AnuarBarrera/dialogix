from django.db import models

class Conversation(models.Model):
    conversation_id = models.CharField(max_length=255, unique=True, primary_key=True)
    customer_id = models.CharField(max_length=255)
    channel = models.CharField(max_length=255)
    status = models.CharField(max_length=50, default='active')
    priority = models.CharField(max_length=50, default='low')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'conversation_management_conversation'

class Message(models.Model):
    message_id = models.CharField(max_length=255, unique=True, primary_key=True)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender_type = models.CharField(max_length=50)
    content = models.TextField()
    timestamp = models.DateTimeField()
    metadata = models.JSONField(default=dict)

    class Meta:
        db_table = 'conversation_management_message'
        ordering = ['timestamp']