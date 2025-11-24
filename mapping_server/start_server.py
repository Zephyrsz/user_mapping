#!/usr/bin/env python3
"""
Production server startup script using Gunicorn.
"""

import os
import sys
import multiprocessing
from pathlib import Path

def main():
    """Start Gunicorn server with Uvicorn workers."""
    
    # Get configuration from environment or use defaults
    workers = int(os.getenv("GUNICORN_WORKERS", 4))
    bind = os.getenv("GUNICORN_BIND", "0.0.0.0:8028")
    app_module = "mapping_server.app:app"
    worker_class = "uvicorn.workers.UvicornWorker"
    config_file = str(Path(__file__).parent / "gunicorn_config.py")
    
    # Create logs directory
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Check if gunicorn is available
    try:
        import gunicorn
    except ImportError:
        print("Error: gunicorn is not installed")
        print("Please install it with: pip install gunicorn")
        sys.exit(1)
    
    # Display configuration
    print("=" * 60)
    print("Starting Mapping Server with Gunicorn")
    print("=" * 60)
    print(f"App Module: {app_module}")
    print(f"Workers: {workers}")
    print(f"Bind: {bind}")
    print(f"Worker Class: {worker_class}")
    print(f"Config File: {config_file}")
    print("=" * 60)
    print("")
    
    # Import gunicorn.app.wsgiapp to run the server
    from gunicorn.app.wsgiapp import WSGIApplication
    
    # Build command line arguments
    sys.argv = [
        "gunicorn",
        app_module,
        "--workers", str(workers),
        "--worker-class", worker_class,
        "--bind", bind,
        "--config", config_file,
    ]
    
    # Run Gunicorn
    WSGIApplication().run()

if __name__ == "__main__":
    main()

