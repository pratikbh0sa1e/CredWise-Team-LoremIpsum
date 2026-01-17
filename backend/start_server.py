#!/usr/bin/env python3
"""
Clean startup script for CredWise backend server
Suppresses all warnings for a clean console output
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
    
    print("✅ Server ready!")
    print("📍 Backend: http://127.0.0.1:8001")
    print("📖 API Docs: http://127.0.0.1:8001/docs")
    print("🔧 Admin: http://127.0.0.1:8001/redoc")
    print("=" * 50)
    
    uvicorn.run(
        "server:app",
        host="127.0.0.1",
        port=8001,
        reload=True,
        log_level="info",
        access_log=False
    )