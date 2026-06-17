from datetime import datetime
from typing import Optional


class ClickDocument:
    """MongoDB document structure for clicks."""

    @staticmethod
    def collection_name() -> str:
        return "clicks"

    @staticmethod
    def create_document(
        click_id: str,
        publisher_id: int,
        campaign_id: int,
        tracking_token: str,
        ip: str,
        user_agent: str,
        referer: Optional[str] = None,
        country: Optional[str] = None,
        device_type: Optional[str] = None,
        timestamp: Optional[datetime] = None,
    ) -> dict:
        """Create a click document for MongoDB."""
        return {
            "click_id": click_id,
            "publisher_id": publisher_id,
            "campaign_id": campaign_id,
            "tracking_token": tracking_token,
            "ip": ip,
            "user_agent": user_agent,
            "referer": referer,
            "country": country,
            "device_type": device_type,
            "timestamp": timestamp or datetime.utcnow(),
            "created_at": datetime.utcnow(),
        }

    @staticmethod
    def create_indexes() -> list[tuple[str | list, dict]]:
        """Return list of indexes to create."""
        return [
            ("click_id", {"unique": True}),
            ("publisher_id", {}),
            ("campaign_id", {}),
            ("tracking_token", {}),
            ([("timestamp", -1)], {}),
            ([("publisher_id", 1), ("campaign_id", 1), ("timestamp", -1)], {}),
        ]
