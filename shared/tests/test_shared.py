from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from affiliate_shared.auth import create_token, decode_token
from affiliate_shared.events import ClickEvent, ConversionEvent
from affiliate_shared.schemas import ApiResponse, ok


def test_create_and_decode_token_roundtrip():
    secret = "x" * 32
    token = create_token(
        subject="user-1",
        role="publisher",
        secret=secret,
        algorithm="HS256",
        ttl_seconds=60,
    )
    payload = decode_token(token, secret, "HS256")
    assert payload.sub == "user-1"
    assert payload.role == "publisher"
    assert payload.type == "access"


def test_decode_token_rejects_bad_signature():
    secret = "x" * 32
    token = create_token(
        subject="user-1",
        role="publisher",
        secret=secret,
        algorithm="HS256",
        ttl_seconds=60,
    )
    with pytest.raises(Exception):
        decode_token(token, "y" * 32, "HS256")


def test_api_response_envelope_ok():
    resp = ok({"hello": "world"})
    assert resp.success is True
    assert resp.data == {"hello": "world"}
    assert resp.error is None


def test_click_event_serializable():
    event = ClickEvent(
        click_id=uuid4(),
        publisher_id=uuid4(),
        campaign_id=uuid4(),
        tracking_token="tok",
        ip="1.2.3.4",
        user_agent="ua",
        timestamp=datetime.now(timezone.utc),
    )
    dumped = event.model_dump_json()
    assert "click_id" in dumped


def test_conversion_event_currency_validation():
    with pytest.raises(Exception):
        ConversionEvent(
            conversion_id=uuid4(),
            click_id=uuid4(),
            order_id="o1",
            amount="10",
            currency="USDX",  # too long
            timestamp=datetime.now(timezone.utc),
            idempotency_key="k",
        )
