from dataclasses import dataclass
from enum import Enum

class ConditionOperator(Enum):
    EQUALS = 'equals'
    NOT_EQUALS = 'not_equals'
    GREATER_THAN = 'greater_than'
    LESS_THAN = 'less_than'
    CONTAINS = 'contains'

@dataclass(frozen=True)
class RoutingCondition:
    field: str
    operator: ConditionOperator
    value: str

class ActionType(Enum):
    ASSIGN_AGENT = 'assign_agent'
    SEND_NOTIFICATION = 'send_notification'
    UPDATE_PRIORITY = 'update_priority'
    ESCALATE_TO_AGENT = 'escalate_to_agent'

@dataclass(frozen=True)
class RuleAction:
    action_type: ActionType
    params: dict

@dataclass(frozen=True)
class RulePriority:
    level: int

    def __post_init__(self):
        if not 1 <= self.level <= 100:
            raise ValueError("Priority level must be between 1 and 100")

class EscalationReason(Enum):
    LOW_CONFIDENCE = 'low_confidence'
    CUSTOMER_REQUEST = 'customer_request'
    COMPLEX_QUERY = 'complex_query'
    SENTIMENT_ANALYSIS = 'sentiment_analysis'

class AgentStatus(Enum):
    AVAILABLE = 'available'
    BUSY = 'busy'
    OFFLINE = 'offline'

@dataclass(frozen=True)
class AgentAvailability:
    agent_id: str
    status: AgentStatus

class CaseStatus(Enum):
    OPEN = 'open'
    ASSIGNED = 'assigned'
    RESOLVED = 'resolved'
    CLOSED = 'closed'

# --- Nuevos Value Objects para las reglas de escalación ---

class EscalationRuleType(Enum):
    DOMAIN = 'domain'
    USER = 'user'
    MESSAGE_REASON = 'message_reason'

class EscalationOperation(Enum):
    MARK_AS_READ = 'mark_as_read'
    FORWARD = 'forward'
    RESPOND = 'respond'
    RESPOND_AND_FORWARD = 'respond_and_forward'

class ChannelType(Enum):
    EMAIL = 'email'
    WHATSAPP = 'whatsapp'
    FACEBOOK = 'facebook'