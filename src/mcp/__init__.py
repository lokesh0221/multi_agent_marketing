"""
MCP (Model Context Protocol) Package
Contains MCP server and client implementations.
"""

from .mcp_server import MCPServer, mcp_server

__all__ = [
    'MCPServer',
    'mcp_server'
]
