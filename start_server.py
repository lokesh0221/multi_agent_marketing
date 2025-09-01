#!/usr/bin/env python3
"""
Startup script for the Marketing Multi-Agent System
Launches the MCP server and initializes the agent system
"""

import asyncio
import logging
import uvicorn
from contextlib import asynccontextmanager

from mcp_server import mcp_server
from agent_orchestrator import orchestrator
from memory_system import memory_system
from config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app):
    """Application lifespan manager"""
    # Startup
    logger.info("🚀 Starting Marketing Multi-Agent System...")
    
    try:
        # Initialize memory system
        await memory_system.initialize()
        logger.info("✅ Memory system initialized")
        
        # Initialize agent orchestrator
        await orchestrator.initialize()
        logger.info("✅ Agent orchestrator initialized")
        
        # Initialize MCP server
        await mcp_server.initialize()
        logger.info("✅ MCP server initialized")
        
        logger.info("🎉 System startup complete!")
        logger.info(f"📊 Agent Distribution:")
        logger.info(f"   Lead Triage: {settings.LEAD_TRIAGE_AGENTS}")
        logger.info(f"   Engagement: {settings.ENGAGEMENT_AGENTS}")
        logger.info(f"   Optimizer: {settings.OPTIMIZER_AGENTS}")
        logger.info(f"🌐 MCP Server: http://{settings.MCP_SERVER_HOST}:{settings.MCP_SERVER_PORT}")
        logger.info(f"🔌 WebSocket: ws://{settings.MCP_SERVER_HOST}:{settings.MCP_WEBSOCKET_PORT}")
        
        yield
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}")
        raise
    finally:
        # Shutdown
        logger.info("🛑 Shutting down Marketing Multi-Agent System...")
        
        try:
            await orchestrator.close()
            logger.info("✅ Agent orchestrator closed")
        except Exception as e:
            logger.error(f"❌ Error closing orchestrator: {e}")
        
        try:
            if memory_system.redis:
                await memory_system.redis.close()
            logger.info("✅ Memory system closed")
        except Exception as e:
            logger.error(f"❌ Error closing memory system: {e}")
        
        logger.info("👋 System shutdown complete")

def create_app():
    """Create the FastAPI application with lifespan management"""
    app = mcp_server.app
    app.router.lifespan_context = lifespan
    return app

def main():
    """Main function to start the server"""
    app = create_app()
    
    uvicorn.run(
        app,
        host=settings.MCP_SERVER_HOST,
        port=settings.MCP_SERVER_PORT,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True,
        reload=False  # Set to True for development
    )

if __name__ == "__main__":
    main()
