import uuid
import pytest
from unittest.mock import patch
from src.api.websocket import ws_router
from src.db.models import TaskModel

def test_websocket_router_registration():
    routes = [route.path for route in ws_router.routes]
    assert "/ws/tasks/{task_id}" in routes

@pytest.mark.asyncio
@patch("src.api.router.run_agent_workflow.delay")
async def test_websocket_info_valid_task(mock_celery, async_client):
    # Create task first
    resp = await async_client.post("/api/v1/tasks", json={"prompt": "Test prompt for websocket"})
    assert resp.status_code == 202
    task_id = resp.json()["task_id"]

    # Query websocket info endpoint
    ws_resp = await async_client.get(f"/ws/tasks/{task_id}")
    assert ws_resp.status_code == 200
    data = ws_resp.json()
    assert data["status"] == "available"
    assert data["websocket_url"] == f"ws://localhost:8000/ws/tasks/{task_id}"
    assert data["channel"] == f"task:{task_id}:status"
    assert data["protocol"] == "ws"
    assert data["message_format"]["task_id"] == task_id
    assert data["message_format"]["status"] == "PENDING"

@pytest.mark.asyncio
async def test_websocket_info_invalid_uuid(async_client):
    ws_resp = await async_client.get("/ws/tasks/invalid-uuid-123")
    assert ws_resp.status_code == 400
    assert ws_resp.json() == {"detail": "Invalid task_id format. Must be a valid UUID."}

@pytest.mark.asyncio
async def test_websocket_info_nonexistent_task(async_client):
    fake_id = str(uuid.uuid4())
    ws_resp = await async_client.get(f"/ws/tasks/{fake_id}")
    assert ws_resp.status_code == 404
    assert ws_resp.json() == {"detail": f"Task with ID '{fake_id}' not found."}
