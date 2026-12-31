from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ChannelViewSet, GoogleAuthCallbackView, GmailWebhookView, GoogleAuthInitiateView, GenericWebhookReceiverView

router = DefaultRouter()
router.register(r'', ChannelViewSet, basename='channel')

urlpatterns = [
    path('google/auth/', GoogleAuthInitiateView.as_view(), name='google-auth-initiate'),
    path('google/callback/', GoogleAuthCallbackView.as_view(), name='google-auth-callback'),
    path('gmail/webhook/', GmailWebhookView.as_view(), name='gmail-webhook'),
    path('generic-webhook/', GenericWebhookReceiverView.as_view(), name='generic-webhook'),
    path('', include(router.urls)),
]
