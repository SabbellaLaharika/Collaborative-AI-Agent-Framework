import json
import logging
import asyncio
import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from sqlalchemy.orm import Session
import redis.asyncio as aioredis

from src.config.settings import settings
from src.db.session import get_db
from src.db.models import TaskModel
from src.api.schemas import (
    WebSocketInfoResponse,
    WebSocketMessageSchema,
    HTTPError400Detail,
    HTTPError404Detail,
)

logger = logging.getLogger(__name__)

ws_router = APIRouter(tags=["WebSockets"])

@ws_router.get(
    "/ws/tasks/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=WebSocketInfoResponse,
    summary="WebSocket Task Stream Info & Connection Guide",
    description=(
        "Retrieves connection parameters, Redis Pub/Sub channel, and streaming frame schema "
        "for the real-time WebSocket status stream of a specific task."
    ),
    responses={
        400: {"model": HTTPError400Detail, "description": "Invalid UUID format supplied"},
        404: {"model": HTTPError404Detail, "description": "Task not found in PostgreSQL database"},
    }
)
def get_websocket_task_info(task_id: str, db: Session = Depends(get_db)):
    """Informational endpoint providing typed schema, connection details, and validation for WebSocket streaming."""
    try:
        task_uuid = uuid.UUID(task_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid task_id format. Must be a valid UUID."
        )

    task = db.query(TaskModel).filter(TaskModel.id == task_uuid).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID '{task_id}' not found."
        )

    return WebSocketInfoResponse(
        status="available",
        websocket_url=f"ws://localhost:8000/ws/tasks/{task_id}",
        channel=f"task:{task_id}:status",
        protocol="ws",
        message_format=WebSocketMessageSchema(
            task_id=task_id,
            status=task.status
        )
    )

@ws_router.websocket("/ws/tasks/{task_id}")
async def websocket_task_status(websocket: WebSocket, task_id: str):
    """
    WebSocket endpoint providing real-time task status updates.
    Subscribes to Redis Pub/Sub channel task:<task_id>:status and streams JSON payload frames to client.
    Message format: {"task_id": "<uuid_string>", "status": "<new_status_string>"}
    """
    try:
        uuid.UUID(task_id)
    except ValueError:
        await websocket.close(code=1008, reason="Invalid task UUID format")
        return

    await websocket.accept()
    logger.info(f"WebSocket client connected for task {task_id}")

    redis_client = None
    pubsub = None
    try:
        redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        pubsub = redis_client.pubsub()
        channel_name = f"task:{task_id}:status"

        await pubsub.subscribe(channel_name)
        logger.info(f"Subscribed WebSocket to Redis channel '{channel_name}'")

        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message and message.get("type") == "message":
                data = message.get("data")
                if data:
                    try:
                        payload = json.loads(data) if isinstance(data, str) else data
                    except Exception:
                        payload = {"task_id": task_id, "status": str(data)}

                    await websocket.send_json(payload)

            await asyncio.sleep(0.1)

    except WebSocketDisconnect:
        logger.info(f"WebSocket client disconnected for task {task_id}")
    except Exception as e:
        logger.error(f"Error in WebSocket status streaming for task {task_id}: {e}")
    finally:
        if pubsub:
            await pubsub.unsubscribe()
            await pubsub.close()
        if redis_client:
            await redis_client.close()
