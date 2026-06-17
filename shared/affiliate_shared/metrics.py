"""Prometheus metrics — exposes /metrics + custom counters/histograms."""
from __future__ import annotations

from typing import TYPE_CHECKING

from prometheus_client import Counter, Histogram
from prometheus_fastapi_instrumentator import Instrumentator

if TYPE_CHECKING:
    from fastapi import FastAPI

# Custom business metrics (registered globally so any service can import + emit)
clicks_total = Counter(
    "affiliate_clicks_total",
    "Total click events accepted by tracking-service",
    ["campaign_id"],
)
conversions_total = Counter(
    "affiliate_conversions_total",
    "Total conversion events accepted by postback-service",
    ["status"],
)
postback_duplicates_total = Counter(
    "affiliate_postback_duplicates_total",
    "Postback requests rejected due to duplicate idempotency_key",
)
redirect_latency_seconds = Histogram(
    "affiliate_redirect_latency_seconds",
    "Latency of /click redirect path",
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
)
worker_processed_total = Counter(
    "affiliate_worker_processed_total",
    "Events processed by event-worker",
    ["topic", "result"],
)


def setup_metrics(app: "FastAPI") -> None:
    Instrumentator(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        excluded_handlers=["/metrics", "/health/.*"],
    ).instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)


def install_metrics(app: "FastAPI", service_name: str | None = None) -> None:
    setup_metrics(app)

