from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from ..application.services import ConversationApplicationService
from ..infrastructure.repositories import DjangoConversationRepository
from core.channel_integration.infrastructure.repositories import DjangoCustomerRepository
from .serializers import (
    ConversationSerializer, 
    StartConversationSerializer, 
    AddMessageSerializer
)

class ConversationStartView(APIView):
    """
    API View para iniciar una nueva conversación.
    """
    def post(self, request, *args, **kwargs):
        serializer = StartConversationSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data
            service = ConversationApplicationService(
                DjangoConversationRepository(),
                DjangoCustomerRepository()
            )
            try:
                conversation_dto = service.start_new_conversation(
                    tenant_id=data['tenant_id'],
                    user_id=data['user_id'],
                    channel_id=data['channel_id'],
                    initial_message=data['initial_message']
                )
                print(f"DEBUG: Conversation DTO before serialization: {conversation_dto}")
                response_serializer = ConversationSerializer(conversation_dto)
                return Response(response_serializer.data, status=status.HTTP_201_CREATED)
            except ValueError as e:
                print(f"DEBUG: ValueError in start_new_conversation: {e}")
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        print(f"DEBUG: Serializer errors: {serializer.errors}")
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ConversationDetailView(APIView):
    """
    API View para obtener detalles de una conversación.
    """
    def get(self, request, conversation_id, *args, **kwargs):
        service = ConversationApplicationService(
            DjangoConversationRepository(),
            DjangoCustomerRepository()
        )
        try:
            conversation_dto = service.get_conversation_details(conversation_id)
            serializer = ConversationSerializer(conversation_dto)
            return Response(serializer.data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)

class MessageAddView(APIView):
    """
    API View para añadir un mensaje a una conversación.
    """
    def post(self, request, conversation_id, *args, **kwargs):
        serializer = AddMessageSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data
            service = ConversationApplicationService(
                DjangoConversationRepository(),
                DjangoCustomerRepository()
            )
            try:
                conversation_dto = service.add_message_to_conversation(
                    conversation_id=conversation_id,
                    content=data['content'],
                    sender=data['sender']
                )
                response_serializer = ConversationSerializer(conversation_dto)
                return Response(response_serializer.data, status=status.HTTP_200_OK)
            except ValueError as e:
                return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)