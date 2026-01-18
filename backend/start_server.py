#!/usr/bin/env python3
"""
Clean startup script for CredWise backend server
Supports both local development and production deployment
"""

import warnings
import os
import sys

# Suppress all warnings
warnings.filterwarnings("ignore")
os.environ['PYTHONWARNINGS'] = 'ignore'
os.environ['PASSLIB_SILENCE_BCRYPT_WARNINGS'] = '1'

# Redirect stderr to suppress bcrypt warnings
import io
from contextlib import redirect_stderr

# Import and run the server
if __name__ == "__main__":
    print("🚀 Starting CredWise API Server...")
    print("=" * 50)
    
    # Suppress stderr during import
    with redirect_stderr(io.StringIO()):
        from server import app
    
    import uvicorn
    
    # Get port from environment (Render sets PORT env var)
    port = int(os.environ.get("PORT", 8000))
    
    # Use 0.0.0.0 for production (Render) or 127.0.0.1 for local
    host = "0.0.0.0" if os.environ.get("RENDER") else "127.0.0.1"
    
    print("✅ Server ready!")
    print(f"📍 Backend: http://{host}:{port}")
    print(f"📖 API Docs: http://{host}:{port}/docs")
    print(f"🔧 Admin: http://{host}:{port}/redoc")
    print("=" * 50)
    
    uvicorn.run(
        "server:app",
        host=host,
        port=port,
        reload=False if os.environ.get("RENDER") else True,
        log_level="info",
        access_log=False
    )