import uuid
import pytest
from core.channel_integration.domain.entities import Channel, Customer
from core.channel_integration.domain.value_objects import ChannelType, ChannelConfiguration, ContactInfo

def test_channel_creation():
    channel = Channel(
        tenant_id=uuid.uuid4(),
        type=ChannelType.EMAIL,
        configuration=ChannelConfiguration(api_key="test", api_secret="test"),
        is_active=True,
    )
    assert channel.type == ChannelType.EMAIL
    assert channel.validate_config() is True

def test_channel_connection():
    channel = Channel(
        tenant_id=uuid.uuid4(),
        type=ChannelType.EMAIL,
        configuration=ChannelConfiguration(api_key="key", api_secret="secret")
    )
    channel.connect()
    assert channel.is_active is True

def test_customer_creation():
    customer = Customer(
        tenant_id=uuid.uuid4(),
        contact_info=[ContactInfo(value="test@example.com")]
    )
    assert customer.name is None

def test_customer_identification():
    customer = Customer(
        tenant_id=uuid.uuid4(),
        contact_info=[]
    )
    customer.identify(name="Test Customer", contact=ContactInfo(value="123456789"))
    assert customer.name == "Test Customer"
    assert len(customer.contact_info) == 1
