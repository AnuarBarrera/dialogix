from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
import json
import uuid

from core.routing_escalation.application.dtos import CreateEscalationRuleCommand
from core.routing_escalation.application.escalation_services import EscalationApplicationService
from core.routing_escalation.infrastructure.repositories import (
    DjangoEscalationRuleRepository, DjangoEscalationLogRepository, DjangoErrorInteractionRepository
)
from core.tenant_management.infrastructure.repositories import DjangoTenantRepository
from core.routing_escalation.domain.value_objects import EscalationRuleType, EscalationOperation

class Command(BaseCommand):
    help = 'Crea una nueva regla de escalación'

    def add_arguments(self, parser):
        parser.add_argument('--tenant-id', type=str, required=True, help='ID del tenant')
        parser.add_argument('--rule-type', type=str, required=True, choices=['domain', 'user', 'message_reason'], help='Tipo de regla')
        parser.add_argument('--message-reason', type=str, help='Razón del mensaje (solo para reglas de tipo message_reason)')
        parser.add_argument('--conditions', type=str, required=True, help='Condiciones en formato JSON')
        parser.add_argument('--action-type', type=str, required=True, choices=['mark_as_read', 'forward', 'respond', 'respond_and_forward'], help='Tipo de acción')
        parser.add_argument('--forward-email', type=str, help='Email para reenvío/escalación')
        parser.add_argument('--reply-template', type=str, help='Plantilla de respuesta')

    def handle(self, *args, **options):
        tenant_id = uuid.UUID(options['tenant_id'])
        rule_type = EscalationRuleType(options['rule_type'])
        message_reason = options['message_reason']
        try:
            conditions = json.loads(options['conditions'])
        except json.JSONDecodeError as e:
            raise CommandError(f'--conditions no es JSON válido: {e}')
        action_type = EscalationOperation(options['action_type'])
        forward_email = options['forward_email']
        reply_template = options['reply_template']

        # Crear repositorios
        rule_repository = DjangoEscalationRuleRepository()
        log_repository = DjangoEscalationLogRepository()
        error_repository = DjangoErrorInteractionRepository()
        tenant_repository = DjangoTenantRepository()

        # Crear servicio de aplicación
        escalation_service = EscalationApplicationService(
            rule_repository, log_repository, error_repository, tenant_repository
        )

        # Crear comando
        command = CreateEscalationRuleCommand(
            tenant_id=tenant_id,
            rule_type=rule_type,
            message_reason=message_reason,
            conditions=conditions,
            action_type=action_type,
            forward_email=forward_email,
            reply_template=reply_template
        )

        # Ejecutar comando
        try:
            with transaction.atomic():
                rule_dto = escalation_service.create_escalation_rule(command)
                self.stdout.write(
                    self.style.SUCCESS(f'Regla de escalación creada exitosamente con ID: {rule_dto.rule_id}')
                )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error al crear la regla de escalación: {str(e)}')
            )