#!/usr/bin/env python3
"""
Start API Server for Marketing Multi-Agent System
"""

import uvicorn
from .api_server import app

if __name__ == "__main__":
    print("🚀 Starting Marketing Multi-Agent System API Server...")
    print("📍 Server will be available at: http://localhost:8000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=False
    )
