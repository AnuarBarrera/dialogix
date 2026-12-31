from django.core.management.base import BaseCommand
from core.routing_escalation.infrastructure.models import EscalationRuleModel
import json

class Command(BaseCommand):
    help = 'Crea reglas de escalación de ejemplo para un tenant'

    def add_arguments(self, parser):
        parser.add_argument('tenant_id', type=str, help='ID del tenant')
        parser.add_argument('--delete-existing', action='store_true', help='Eliminar reglas existentes antes de crear nuevas')

    def handle(self, *args, **options):
        tenant_id = options['tenant_id']
        delete_existing = options['delete_existing']

        if delete_existing:
            self.stdout.write(f'Eliminando reglas de escalación existentes para el tenant {tenant_id}...')
            EscalationRuleModel.objects.filter(tenant_id=tenant_id).delete()

        # Crear reglas de ejemplo
        rules_data = [
            {
                'tenant_id': tenant_id,
                'rule_type': 'domain',
                'conditions': {'domains': ['important.com', 'vip.com']},
                'action_type': 'respond_and_forward',
                'forward_email': 'support@company.com',
                'reply_template': 'Hemos recibido su mensaje y lo estamos procesando. Un agente se pondrá en contacto con usted pronto.'
            },
            {
                'tenant_id': tenant_id,
                'rule_type': 'user',
                'conditions': {'users': ['ceo@company.com', 'cto@company.com']},
                'action_type': 'forward',
                'forward_email': 'executive-support@company.com'
            },
            {
                'tenant_id': tenant_id,
                'rule_type': 'message_reason',
                'message_reason': 'urgent',
                'conditions': {'keywords': ['urgente', 'emergencia', 'importante']},
                'action_type': 'respond',
                'reply_template': 'Gracias por su mensaje. Hemos identificado que es urgente y un agente se pondrá en contacto con usted de inmediato.'
            }
        ]

        for rule_data in rules_data:
            rule = EscalationRuleModel.objects.create(**rule_data)
            self.stdout.write(f'Creada regla de escalación: {rule.id}')

        self.stdout.write(
            self.style.SUCCESS(f'Proceso completado. Se han creado {len(rules_data)} reglas de escalación para el tenant {tenant_id}')
        )