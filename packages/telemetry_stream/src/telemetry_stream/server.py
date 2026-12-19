"""FastAPI/ASGI telemetry ingest, WebSocket, and SSE streaming server."""

from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import ValidationError

from telemetry_stream.bus import Subscriber
from telemetry_stream.config import Settings
from telemetry_stream.filters import parse_since, parse_topic_filter
from telemetry_stream.metrics import StreamMetrics
from telemetry_stream.runtime import Runtime
from telemetry_stream.schemas import TelemetryEvent

logger = logging.getLogger(__name__)


def _event_json(event: TelemetryEvent) -> str:
    return json.dumps(event.to_wire(), separators=(",", ":"))


def _sse_event(event: TelemetryEvent) -> str:
    return f"id: {event.seq}\nevent: telemetry\ndata: {_event_json(event)}\n\n"


def create_app(settings: Settings | None = None, metrics: StreamMetrics | None = None) -> FastAPI:
    settings = settings or Settings()
    metrics = metrics or StreamMetrics()
    runtime = Runtime(settings, metrics)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await runtime.start()
        yield
        await runtime.stop()

    app = FastAPI(
        title="Smart Building Telemetry Stream",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.settings = settings
    app.state.metrics = metrics
    app.state.runtime = runtime

    @app.get("/healthz")
    async def healthz() -> dict[str, Any]:
        return {
            "status": "ok",
            "seq": runtime.bus.latest_seq,
            "subscribers": runtime.bus.subscriber_count,
        }

    @app.get("/readyz")
    async def readyz() -> JSONResponse:
        payload = await runtime.readiness()
        status = 200 if payload["ready"] else 503
        return JSONResponse(payload, status_code=status)

    @app.get("/metrics")
    async def prometheus_metrics() -> Response:
        return Response(content=metrics.render(), media_type="text/plain; version=0.0.4")

    @app.post("/v1/ingest")
    async def ingest(request: Request) -> dict[str, Any]:
        try:
            body = await request.json()
        except Exception as exc:
            metrics.ingest_rejected_total.labels(reason="invalid_json").inc()
            raise HTTPException(status_code=400, detail="invalid JSON body") from exc

        frames_payload: list[Any]
        if isinstance(body, dict) and "frames" in body:
            if not isinstance(body["frames"], list) or not body["frames"]:
                metrics.ingest_rejected_total.labels(reason="empty_batch").inc()
                raise HTTPException(status_code=400, detail="frames must be a non-empty list")
            frames_payload = body["frames"]
        elif isinstance(body, list):
            if not body:
                metrics.ingest_rejected_total.labels(reason="empty_batch").inc()
                raise HTTPException(status_code=400, detail="batch must be a non-empty list")
            frames_payload = body
        elif isinstance(body, dict):
            frames_payload = [body]
        else:
            metrics.ingest_rejected_total.labels(reason="invalid_body").inc()
            raise HTTPException(status_code=400, detail="body must be a frame or batch")

        if len(frames_payload) > settings.ingest_batch_limit:
            metrics.ingest_rejected_total.labels(reason="batch_limit").inc()
            raise HTTPException(
                status_code=413,
                detail=f"batch exceeds limit of {settings.ingest_batch_limit}",
            )

        accepted: list[dict[str, Any]] = []
        try:
            for payload in frames_payload:
                if not isinstance(payload, dict):
                    metrics.ingest_rejected_total.labels(reason="schema").inc()
                    raise HTTPException(status_code=422, detail="each frame must be an object")
                event = await runtime.ingest_payload(payload)
                accepted.append({"seq": event.seq, "frame_type": event.frame.frame_type.value})
        except ValidationError as exc:
            metrics.ingest_rejected_total.labels(reason="schema").inc()
            raise HTTPException(status_code=422, detail=exc.errors()) from exc

        return {
            "accepted": len(accepted),
            "latest_seq": runtime.bus.latest_seq,
            "events": accepted,
        }

    @app.get("/v1/replay")
    async def replay(
        request: Request,
        since: int = Query(default=0, ge=0),
        limit: int = Query(default=1000, ge=1, le=10_000),
    ) -> dict[str, Any]:
        topic_filter = parse_topic_filter(request.query_params)
        result = runtime.bus.replay(since=since, topic_filter=topic_filter, limit=limit)
        return {
            "gap": result.gap,
            "oldest_seq": result.oldest_seq,
            "latest_seq": result.latest_seq,
            "events": [event.to_wire() for event in result.events],
        }

    @app.get("/v1/stream/sse")
    async def sse_stream(request: Request) -> StreamingResponse:
        topic_filter = parse_topic_filter(request.query_params)
        since = parse_since(request.query_params, request.headers.get("last-event-id"))
        subscriber = runtime.bus.subscribe(topic_filter, transport="sse")

        async def event_generator():
            cursor = since
            try:
                replay = runtime.bus.replay(since=cursor, topic_filter=topic_filter)
                if replay.gap:
                    yield (
                        "event: gap\n"
                        f"data: {json.dumps({'oldest_seq': replay.oldest_seq, 'latest_seq': replay.latest_seq})}\n\n"
                    )
                for event in replay.events:
                    cursor = event.seq
                    yield _sse_event(event)
                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        item = await asyncio.wait_for(
                            subscriber.queue.get(),
                            timeout=settings.sse_heartbeat_seconds,
                        )
                    except TimeoutError:
                        yield ": heartbeat\n\n"
                        continue
                    if item is None or subscriber.closed:
                        break
                    if item.seq <= cursor:
                        continue
                    cursor = item.seq
                    yield _sse_event(item)
            finally:
                runtime.bus.unsubscribe(subscriber)

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @app.websocket("/v1/stream/ws")
    async def ws_stream(websocket: WebSocket) -> None:
        await websocket.accept()
        try:
            topic_filter = parse_topic_filter(websocket.query_params)
            since = parse_since(websocket.query_params)
        except ValueError as exc:
            await websocket.send_json({"type": "error", "detail": str(exc)})
            await websocket.close(code=4400)
            return

        subscriber = runtime.bus.subscribe(topic_filter, transport="websocket")
        cursor = since
        try:
            replay = runtime.bus.replay(since=cursor, topic_filter=topic_filter)
            await websocket.send_json(
                {
                    "type": "replay_start",
                    "gap": replay.gap,
                    "oldest_seq": replay.oldest_seq,
                    "latest_seq": replay.latest_seq,
                    "count": len(replay.events),
                }
            )
            for event in replay.events:
                cursor = event.seq
                await websocket.send_json({"type": "event", **event.to_wire()})
            await websocket.send_json({"type": "live", "seq": cursor})

            sender = asyncio.create_task(_ws_sender(websocket, subscriber, cursor))
            receiver = asyncio.create_task(_ws_receiver(websocket, subscriber))
            done, pending = await asyncio.wait(
                {sender, receiver},
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
            for task in done:
                if task.cancelled():
                    continue
                exc = task.exception()
                if exc and not isinstance(exc, WebSocketDisconnect):
                    logger.debug("websocket task ended: %s", exc)
        except WebSocketDisconnect:
            pass
        finally:
            runtime.bus.unsubscribe(subscriber)

    return app


async def _ws_sender(websocket: WebSocket, subscriber: Subscriber, cursor: int) -> None:
    while True:
        item = await subscriber.queue.get()
        if item is None or subscriber.closed:
            await websocket.send_json(
                {
                    "type": "closed",
                    "reason": "backpressure" if subscriber.dropped else "unsubscribed",
                    "dropped": subscriber.dropped,
                }
            )
            await websocket.close()
            return
        if item.seq <= cursor:
            continue
        cursor = item.seq
        await websocket.send_json({"type": "event", **item.to_wire()})


async def _ws_receiver(websocket: WebSocket, subscriber: Subscriber) -> None:
    while True:
        message = await websocket.receive_json()
        op = message.get("op")
        if op == "ping":
            await websocket.send_json({"type": "pong"})
        elif op == "subscribe":
            subscriber.topic_filter = parse_topic_filter(message)
            await websocket.send_json({"type": "subscribed"})
        elif op == "close":
            await websocket.close()
            return


app = create_app()
