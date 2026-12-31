
from django.urls import path
from .views import (
    ConversationStartView, 
    ConversationDetailView, 
    MessageAddView
)

urlpatterns = [
    path('conversations/', ConversationStartView.as_view(), name='conversation-start'),
    path('conversations/<uuid:conversation_id>/', ConversationDetailView.as_view(), name='conversation-detail'),
    path('conversations/<uuid:conversation_id>/messages/', MessageAddView.as_view(), name='message-add'),
]
