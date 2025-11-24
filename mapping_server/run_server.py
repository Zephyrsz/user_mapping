"""
Run the FastAPI server.
"""

import uvicorn
import sys
from pathlib import Path

if __name__ == "__main__":
    # Get host and port from command line or use defaults
    host = sys.argv[1] if len(sys.argv) > 1 else "0.0.0.0"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    
    print(f"Starting Mapping Server on http://{host}:{port}")
    print(f"API Documentation: http://{host}:{port}/docs")
    print(f"ReDoc Documentation: http://{host}:{port}/redoc")
    print(f"Health Check: http://{host}:{port}/health")
    print(f"\nPress CTRL+C to stop the server\n")
    
    uvicorn.run(
        "mapping_server.app:app",
        host=host,
        port=port,
        reload=True,  # Enable auto-reload during development
        log_level="info"
    )

