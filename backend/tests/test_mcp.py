"""Tests for the MCP Streamable HTTP endpoint."""
import json


def _parse_sse(response_text: str) -> dict:
    """Minimal parser for the SSE-style responses returned by MCP Streamable HTTP."""
    for line in response_text.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            return json.loads(line[len("data:") :].strip())
    raise ValueError(f"no data event in response: {response_text!r}")


def test_mcp_initialize(client):
    response = client.post(
        "/mcp/",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "0.1"},
            },
        },
    )
    assert response.status_code == 200
    assert "mcp-session-id" in response.headers
    body = _parse_sse(response.text)
    assert body["jsonrpc"] == "2.0"
    assert body["id"] == 1
    assert body["result"]["serverInfo"]["name"] == "warehouse-receiving"
    assert body["result"]["protocolVersion"] == "2025-06-18"


def test_mcp_tools_list(client):
    init = client.post(
        "/mcp/",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "0.1"},
            },
        },
    )
    session_id = init.headers["mcp-session-id"]

    response = client.post(
        "/mcp/",
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        headers={"mcp-session-id": session_id},
    )
    assert response.status_code == 200
    body = _parse_sse(response.text)
    assert body["id"] == 2
    tools = body["result"]["tools"]
    assert any(tool["name"] == "ping" for tool in tools)


def test_mcp_tools_call_ping(client):
    init = client.post(
        "/mcp/",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "0.1"},
            },
        },
    )
    session_id = init.headers["mcp-session-id"]

    response = client.post(
        "/mcp/",
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "ping", "arguments": {}},
        },
        headers={"mcp-session-id": session_id},
    )
    assert response.status_code == 200
    body = _parse_sse(response.text)
    assert body["id"] == 3
    assert not body["result"]["isError"]
    text_items = [item for item in body["result"]["content"] if item["type"] == "text"]
    assert text_items[0]["text"] == "pong"
