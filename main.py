#!/usr/bin/env python3
"""
Main entry point for the Marketing Multi-Agent System
"""

import sys
import os

# Add src to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.api import app
from src.agents import orchestrator
from src.memory import memory_system
from src.mcp import mcp_server
import uvicorn

def main():
    """Main function to start the system"""
    print("🚀 Starting Marketing Multi-Agent System...")
    print("📍 API Server: http://localhost:8000")
    print("📚 Documentation: http://localhost:8000/docs")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=False
    )

if __name__ == "__main__":
    main()
