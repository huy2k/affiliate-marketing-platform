from __future__ import annotations

import uuid
import pytest
from httpx import AsyncClient

from affiliate_shared.auth import create_token
from app.core.config import get_settings


def get_auth_headers(user_id: str | uuid.UUID, role: str) -> dict[str, str]:
    settings = get_settings()
    token = create_token(
        subject=str(user_id),
        role=role,
        secret=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        ttl_seconds=3600,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health/live")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True


@pytest.mark.asyncio
async def test_campaign_crud_and_application_flow(client: AsyncClient):
    advertiser_id = uuid.uuid4()
    publisher_id = uuid.uuid4()
    other_advertiser_id = uuid.uuid4()

    adv_headers = get_auth_headers(advertiser_id, "advertiser")
    pub_headers = get_auth_headers(publisher_id, "publisher")
    other_adv_headers = get_auth_headers(other_advertiser_id, "advertiser")

    # 1. Create a public campaign
    campaign_payload = {
        "name": "Summer Promo",
        "description": "Public campaign for summer promo",
        "advertiser_id": str(advertiser_id),
        "visibility": "public",
        "payout_type": "cpa",
        "payout_value": "15.50",
        "currency": "USD",
        "allowed_traffic_types": "social,search",
        "geo_whitelist": "US,CA",
        "destination_url": "https://advertiser.com/promo",
    }

    # Should fail if not authenticated/authorized (e.g., publisher attempts to create)
    response = await client.post("/api/v1/campaigns", json=campaign_payload, headers=pub_headers)
    assert response.status_code == 403

    # Successful campaign creation by advertiser
    response = await client.post("/api/v1/campaigns", json=campaign_payload, headers=adv_headers)
    assert response.status_code == 201
    res_data = response.json()
    assert res_data["success"] is True
    campaign_id = res_data["data"]["id"]
    assert res_data["data"]["name"] == "Summer Promo"
    assert res_data["data"]["status"] == "draft"  # defaults to draft

    # 2. Get the campaign
    response = await client.get(f"/api/v1/campaigns/{campaign_id}")
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Summer Promo"

    # Get non-existent campaign
    fake_campaign_id = uuid.uuid4()
    response = await client.get(f"/api/v1/campaigns/{fake_campaign_id}")
    assert response.status_code == 404

    # 3. Update campaign to active (required so publishers can apply)
    update_payload = {"status": "active"}
    # Fail if updated by another advertiser
    response = await client.patch(
        f"/api/v1/campaigns/{campaign_id}", json=update_payload, headers=other_adv_headers
    )
    assert response.status_code == 403

    # Success when updated by owner advertiser
    response = await client.patch(
        f"/api/v1/campaigns/{campaign_id}", json=update_payload, headers=adv_headers
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "active"

    # 4. List Active Campaigns
    response = await client.get("/api/v1/campaigns")
    assert response.status_code == 200
    active_campaigns = response.json()["data"]
    assert len(active_campaigns) > 0
    assert any(c["id"] == campaign_id for c in active_campaigns)

    # 5. Publisher applies to public campaign (should be auto-approved)
    app_payload = {
        "publisher_id": str(publisher_id),
        "campaign_id": campaign_id,
        "note": "Let's promote this!",
        "website_url": "https://publisher.com",
    }
    # Fail if applying for another publisher
    bad_app_payload = app_payload.copy()
    bad_app_payload["publisher_id"] = str(uuid.uuid4())
    response = await client.post("/api/v1/applications", json=bad_app_payload, headers=pub_headers)
    assert response.status_code == 403

    # Success applying for self on public campaign
    response = await client.post("/api/v1/applications", json=app_payload, headers=pub_headers)
    assert response.status_code == 201
    app_data = response.json()["data"]
    assert app_data["status"] == "approved"  # Public campaign -> auto-approved
    assert app_data["tracking_token"] is not None
    app_id = app_data["id"]

    # Duplicate application fails
    response = await client.post("/api/v1/applications", json=app_payload, headers=pub_headers)
    assert response.status_code == 409

    # 6. List publisher applications
    response = await client.get(f"/api/v1/applications/publisher/{publisher_id}", headers=pub_headers)
    assert response.status_code == 200
    pub_apps = response.json()["data"]
    assert any(a["id"] == app_id for a in pub_apps)

    # Fail viewing other publisher's applications
    response = await client.get(f"/api/v1/applications/publisher/{uuid.uuid4()}", headers=pub_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_private_campaign_application_flow(client: AsyncClient):
    advertiser_id = uuid.uuid4()
    publisher_id = uuid.uuid4()

    adv_headers = get_auth_headers(advertiser_id, "advertiser")
    pub_headers = get_auth_headers(publisher_id, "publisher")

    # 1. Create a private campaign
    campaign_payload = {
        "name": "VIP Promo",
        "description": "Private campaign",
        "advertiser_id": str(advertiser_id),
        "visibility": "private",
        "payout_value": "10.00",
        "destination_url": "https://advertiser.com/vip",
    }
    response = await client.post("/api/v1/campaigns", json=campaign_payload, headers=adv_headers)
    assert response.status_code == 201
    campaign_id = response.json()["data"]["id"]

    # Try applying while it is draft -> 403 campaign_not_active
    app_payload = {
        "publisher_id": str(publisher_id),
        "campaign_id": campaign_id,
        "website_url": "https://pub.com",
    }
    response = await client.post("/api/v1/applications", json=app_payload, headers=pub_headers)
    assert response.status_code == 403

    # Activate the campaign
    response = await client.patch(
        f"/api/v1/campaigns/{campaign_id}", json={"status": "active"}, headers=adv_headers
    )
    assert response.status_code == 200

    # Apply to private campaign -> should status: pending
    response = await client.post("/api/v1/applications", json=app_payload, headers=pub_headers)
    assert response.status_code == 201
    app_data = response.json()["data"]
    assert app_data["status"] == "pending"
    assert app_data["tracking_token"] is None
    application_id = app_data["id"]

    # 2. List campaign applications (advertiser view)
    # Fail if another user lists campaign applications
    response = await client.get(f"/api/v1/applications/campaign/{campaign_id}", headers=pub_headers)
    assert response.status_code == 403

    # Success advertiser views campaign applications
    response = await client.get(f"/api/v1/applications/campaign/{campaign_id}", headers=adv_headers)
    assert response.status_code == 200
    camp_apps = response.json()["data"]
    assert any(a["id"] == application_id for a in camp_apps)

    # 3. Review application (advertiser approves)
    # Fail review if not the owner advertiser
    other_adv_headers = get_auth_headers(uuid.uuid4(), "advertiser")
    response = await client.patch(
        f"/api/v1/applications/{application_id}",
        json={"status": "approved"},
        headers=other_adv_headers,
    )
    assert response.status_code == 403

    # Success review by owner advertiser
    response = await client.patch(
        f"/api/v1/applications/{application_id}",
        json={"status": "approved"},
        headers=adv_headers,
    )
    assert response.status_code == 200
    reviewed_data = response.json()["data"]
    assert reviewed_data["status"] == "approved"
    assert reviewed_data["tracking_token"] is not None

    # Reviewing again should fail -> 409 already reviewed
    response = await client.patch(
        f"/api/v1/applications/{application_id}",
        json={"status": "rejected"},
        headers=adv_headers,
    )
    assert response.status_code == 409
