"""
URL configuration for saas_chatbot project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenRefreshView,
)
# Use our custom view for obtaining the token
from core.tenant_management.interfaces.views import MyTokenObtainPairView, UserRegistrationView, SubscriptionViewSet
from .views import health_check
from django.conf import settings
from django.conf.urls.static import static

# Custom error handlers for security
handler400 = 'core.shared.error_handlers.handler400'
handler403 = 'core.shared.error_handlers.handler403'
handler404 = 'core.shared.error_handlers.handler404'
handler500 = 'core.shared.error_handlers.handler500'

# Manually define the view for the new top-level route
my_subscription_view = SubscriptionViewSet.as_view({'get': 'my_subscription'})

urlpatterns = [
    path('', health_check, name='health_check'), # Health check endpoint
    path('health/', health_check, name='health'), # Health check endpoint for Docker
    path('admin/', admin.site.urls),
    
    # Tenant Management URLs are now fully handled by its own urls.py
    path('api/v1/tenants/', include(('core.tenant_management.interfaces.urls', 'tenant_management'), namespace='tenant_management')),

    path('api/v1/conversations/', include('core.conversation_management.interfaces.urls')),
    path('api/v1/channels/', include('core.channel_integration.interfaces.urls')),
    path('api/v1/routing/', include(('core.routing_escalation.interfaces.urls', 'routing_escalation'), namespace='routing_escalation')),
]

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
