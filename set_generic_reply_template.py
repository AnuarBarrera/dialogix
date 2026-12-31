import os
import sys
import django

# Configure Django environment
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'saas_chatbot.settings')
django.setup()

from core.routing_escalation.infrastructure.models import EscalationRuleModel
from core.routing_escalation.domain.value_objects import EscalationOperation

def set_generic_reply_templates():
    """
    Finds all 'respond_and_forward' and 'respond' rules that have an empty
    reply_template and sets a generic default message.
    """
    generic_template = "Tu correo es muy importante para nosotros, en breve un asesor se contactará contigo."
    action_types = [
        EscalationOperation.RESPOND.value,
        EscalationOperation.RESPOND_AND_FORWARD.value
    ]
    
    # Find rules with empty or null reply_template
    rules_to_update = EscalationRuleModel.objects.filter(
        action_type__in=action_types
    ).filter(
        reply_template__isnull=True
    ) | EscalationRuleModel.objects.filter(
        action_type__in=action_types,
        reply_template=""
    )

    if not rules_to_update.exists():
        print("No rules found that need updating. All 'respond' rules seem to have a template.")
        return

    print(f"Found {rules_to_update.count()} rule(s) to update with a generic reply template.")

    try:
        updated_count = rules_to_update.update(reply_template=generic_template)
        print(f"Successfully updated {updated_count} rule(s).")
        print(f"The generic template used was: '{generic_template}'")

    except Exception as e:
        print(f"An error occurred during the update: {e}")

if __name__ == "__main__":
    set_generic_reply_templates()
