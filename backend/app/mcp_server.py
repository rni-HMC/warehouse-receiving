"""Hello-world MCP server exposed over Streamable HTTP."""
from mcp.server.mcpserver import MCPServer
from mcp.server.streamable_http_manager import TransportSecuritySettings


def create_mcp_server() -> MCPServer:
    """Return a fresh MCPServer with the hello-world `ping` tool."""
    mcp = MCPServer("warehouse-receiving")

    @mcp.tool()
    def ping() -> str:
        """Hello-world MCP tool. Returns 'pong'."""
        return "pong"

    return mcp


def create_mcp_app(mcp: MCPServer) -> "Starlette":
    """Return a Starlette app that speaks MCP Streamable HTTP at the mount root.

    Host validation is disabled for this project so TestClient (which sends
    Host: testserver) and local curl work without DNS rebinding configuration.
    """
    return mcp.streamable_http_app(
        streamable_http_path="/",
        transport_security=TransportSecuritySettings(validate_host=False),
    )
