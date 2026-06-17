"""Kafka (Redpanda) producer/consumer wrappers using aiokafka."""
from __future__ import annotations

import json
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from affiliate_shared.logging import get_correlation_id, get_logger

logger = get_logger(__name__)


class KafkaProducer:
    """Thin wrapper to produce JSON messages with correlation_id header."""

    def __init__(self, bootstrap_servers: str, client_id: str) -> None:
        self._producer = AIOKafkaProducer(
            bootstrap_servers=bootstrap_servers,
            client_id=client_id,
            enable_idempotence=True,
            acks="all",
        )
        self._started = False

    async def start(self) -> None:
        if not self._started:
            await self._producer.start()
            self._started = True

    async def stop(self) -> None:
        if self._started:
            await self._producer.stop()
            self._started = False

    async def send(self, topic: str, payload: dict[str, Any], key: str | None = None) -> None:
        cid = get_correlation_id()
        headers: list[tuple[str, bytes]] = []
        if cid:
            headers.append(("correlation_id", cid.encode()))
        await self._producer.send_and_wait(
            topic,
            value=json.dumps(payload, default=str).encode(),
            key=key.encode() if key else None,
            headers=headers,
        )
        logger.info("kafka.published", topic=topic, key=key)


class KafkaConsumer:
    """Async iterator consumer with at-least-once semantics + DLQ support."""

    def __init__(
        self,
        bootstrap_servers: str,
        topics: list[str],
        group_id: str,
        client_id: str,
    ) -> None:
        self._consumer = AIOKafkaConsumer(
            *topics,
            bootstrap_servers=bootstrap_servers,
            group_id=group_id,
            client_id=client_id,
            enable_auto_commit=False,
            auto_offset_reset="earliest",
        )
        self._started = False

    async def start(self) -> None:
        if not self._started:
            await self._consumer.start()
            self._started = True

    async def stop(self) -> None:
        if self._started:
            await self._consumer.stop()
            self._started = False

    async def messages(self) -> AsyncIterator[tuple[str, dict[str, Any], dict[str, str]]]:
        """Yields (topic, payload, headers) tuples. Caller commits on success."""
        async for msg in self._consumer:
            try:
                payload = json.loads(msg.value.decode())
            except (ValueError, UnicodeDecodeError):
                logger.error("kafka.invalid_payload", topic=msg.topic)
                await self._consumer.commit()
                continue
            headers = {k: v.decode() for k, v in (msg.headers or [])}
            yield msg.topic, payload, headers
            await self._consumer.commit()


async def with_dlq(
    producer: KafkaProducer,
    handler: Callable[[dict[str, Any]], Awaitable[None]],
    topic: str,
    payload: dict[str, Any],
    dlq_suffix: str = ".dlq",
    max_retries: int = 3,
) -> bool:
    """Run handler with retries; on persistent failure, push to DLQ. Returns success bool."""
    import asyncio

    for attempt in range(max_retries):
        try:
            await handler(payload)
            return True
        except Exception as exc:
            logger.warning(
                "handler.retry",
                topic=topic,
                attempt=attempt + 1,
                error=str(exc),
            )
            await asyncio.sleep(2**attempt * 0.1)
    await producer.send(f"{topic}{dlq_suffix}", payload)
    logger.error("handler.dlq", topic=topic)
    return False
