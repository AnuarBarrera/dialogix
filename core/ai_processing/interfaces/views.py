from rest_framework import viewsets, status
from rest_framework.response import Response
from core.ai_processing.models import AIModel, ProcessingResult
from core.ai_processing.interfaces.serializers import AIModelSerializer, ProcessingResultSerializer
from core.ai_processing.application.services import AIProcessingApplicationService
from core.ai_processing.application.commands import (
    ConfigureModelCommand,
    ProcessMessageCommand,
    GenerateResponseCommand,
    SwitchModelCommand
)
from core.ai_processing.infrastructure.repositories import AIModelRepository, ProcessingResultRepository
from core.tenant_management.infrastructure.repositories import DjangoTenantRepository
from core.tenant_management.application.services import TenantApplicationService

class AIModelViewSet(viewsets.ModelViewSet):
    queryset = AIModel.objects.all()
    serializer_class = AIModelSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Create tenant repository and service for the application service
        tenant_repo = DjangoTenantRepository()
        tenant_service = TenantApplicationService(tenant_repo)
        
        app_service = AIProcessingApplicationService(tenant_repository=tenant_repo, tenant_application_service=tenant_service)
        try:
            command = ConfigureModelCommand(
                model_id=serializer.validated_data['model_id'],
                provider=serializer.validated_data['provider'],
                configuration=serializer.validated_data.get('configuration', {}),
                capabilities=serializer.validated_data.get('capabilities', []),
                cost_per_request=serializer.validated_data['cost_per_request']
            )
            app_service.configure_model(command)
            headers = self.get_success_headers(serializer.validated_data)
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

class ProcessingResultViewSet(viewsets.ModelViewSet):
    queryset = ProcessingResult.objects.all()
    serializer_class = ProcessingResultSerializer

    def process_message(self, request, *args, **kwargs):
        # Asume que el request.data contiene 'model_id', 'message_content', 'tenant_id'
        model_id = request.data.get('model_id')
        message_content = request.data.get('message_content')
        tenant_id = request.data.get('tenant_id')

        if not all([model_id, message_content, tenant_id]):
            return Response({"error": "Missing required fields: model_id, message_content, tenant_id"}, status=status.HTTP_400_BAD_REQUEST)

        # Create tenant repository and service for the application service
        tenant_repo = DjangoTenantRepository()
        tenant_service = TenantApplicationService(tenant_repo)
        
        app_service = AIProcessingApplicationService(tenant_repository=tenant_repo, tenant_application_service=tenant_service)
        try:
            command = ProcessMessageCommand(
                model_id=model_id,
                message_content=message_content,
                tenant_id=tenant_id
            )
            processing_result = app_service.process_message(command)
            serializer = ProcessingResultSerializer(processing_result)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
