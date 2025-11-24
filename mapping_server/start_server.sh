#!/bin/bash

# Mapping Server Start Script
# Production server using Gunicorn with Uvicorn workers

set -e
source /home/ubuntu/anaconda3/bin/activate base
# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR/.." || exit 1

# Configuration
APP_MODULE="mapping_server.app:app"
WORKERS=${GUNICORN_WORKERS:-4}
BIND=${GUNICORN_BIND:-"0.0.0.0:8028"}
WORKER_CLASS="uvicorn.workers.UvicornWorker"
CONFIG_FILE="mapping_server/gunicorn_config.py"

# Create logs directory if it doesn't exist
mkdir -p logs

# Check if gunicorn is installed
if ! command -v gunicorn &> /dev/null; then
    echo "Error: gunicorn is not installed"
    echo "Please install it with: pip install gunicorn"
    exit 1
fi

# Display configuration
echo "=========================================="
echo "Starting Mapping Server"
echo "=========================================="
echo "App Module: $APP_MODULE"
echo "Workers: $WORKERS"
echo "Bind: $BIND"
echo "Worker Class: $WORKER_CLASS"
echo "Config File: $CONFIG_FILE"
echo "=========================================="
echo ""

# Start Gunicorn
exec gunicorn "$APP_MODULE" \
    --workers "$WORKERS" \
    --worker-class "$WORKER_CLASS" \
    --bind "$BIND" \
    --config "$CONFIG_FILE" \
    --chdir "$(pwd)"

