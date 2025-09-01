# API Documentation

This directory contains comprehensive API documentation for the Marketing Multi-Agent System.

## Overview

The Marketing Multi-Agent System provides a comprehensive REST API and WebSocket interface for:
- Lead management and processing
- Campaign optimization and management
- Memory system operations
- Agent status and analytics
- Real-time system updates

## API Specifications

### OpenAPI 3.0 Specification
- [OpenAPI Specification](./openapi.yaml) - Complete API specification in YAML format
- [API Reference](./api-reference.md) - Detailed API reference documentation
- [Authentication](./authentication.md) - Authentication and authorization guide

### API Endpoints

#### Lead Management
- `POST /leads/process` - Process new leads through the agent pipeline
- `POST /leads/{lead_id}/interactions` - Handle lead interactions

#### Campaign Management
- `POST /campaigns/optimize` - Optimize campaign performance
- `POST /campaigns/{campaign_id}/ab-test` - Create A/B tests

#### Memory System
- `POST /memory/short-term` - Store short-term memory
- `GET /memory/short-term/{conversation_id}` - Retrieve memory
- `POST /memory/knowledge-graph` - Add knowledge triples
- `GET /memory/knowledge-graph/{concept}` - Query knowledge graph

#### Analytics
- `GET /analytics/system` - System analytics
- `GET /analytics/agents` - Agent analytics
- `GET /agents/status` - Agent status

#### System Management
- `GET /health` - Health check
- `GET /status` - System status
- `POST /system/restart` - Restart system

#### MCP Endpoints
- `POST /mcp/jsonrpc` - MCP JSON-RPC 2.0 requests
- `WS /mcp/ws/{agent_id}` - MCP WebSocket communication

#### WebSocket
- `WS /ws/{client_id}` - Real-time system updates

## Quick Start

### Base URL
```
http://localhost:8000
```

### Authentication
The API uses JWT-based authentication (configured but not enforced in demo mode).

### Example Request
```bash
curl -X POST "http://localhost:8000/leads/process" \
  -H "Content-Type: application/json" \
  -d '{
    "lead_id": "LEAD-001",
    "company_size": "Enterprise",
    "industry": "Technology",
    "persona": "Decision Maker",
    "region": "North America",
    "preferred_channel": "email",
    "email": "lead@example.com"
  }'
```

### Example Response
```json
{
  "success": true,
  "lead_id": "LEAD-001",
  "result": {
    "agent_id": "LT-001",
    "score": 85,
    "category": "High Value",
    "next_action": "engage"
  },
  "timestamp": "2025-09-01T10:30:00.000Z"
}
```

## Documentation Structure

- [API Reference](./api-reference.md) - Complete endpoint documentation
- [Authentication](./authentication.md) - Security and authentication
- [WebSocket Guide](./websocket-guide.md) - Real-time communication
- [Error Handling](./error-handling.md) - Error codes and responses
- [Rate Limiting](./rate-limiting.md) - API usage limits
- [Examples](./examples/) - Code examples and tutorials

## Interactive Documentation

When the server is running, you can access:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## Testing

Use the provided test clients:
- [Simple API Test](../tests/simple_api_test.py) - Basic functionality testing
- [Async API Client](../tests/test_api_client.py) - Comprehensive API testing
- [WebSocket Test](../tests/websocket_test.py) - Real-time communication testing
