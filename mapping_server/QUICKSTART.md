# Quick Start Guide - FastAPI Server

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure Neo4j connection:
   - Create `neo4j_db.cfg` in parent directory, or
   - Set environment variables: `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`

## Start the Server

### Development Mode (Single Worker)

```bash
# Simple start
python -m mapping_server.run_server

# Custom host/port
python -m mapping_server.run_server 0.0.0.0 8080

# Using uvicorn directly
uvicorn mapping_server.app:app --host 0.0.0.0 --port 8000 --reload
```

### Production Mode (Gunicorn with Multiple Workers)

```bash
# Using shell script (recommended)
chmod +x mapping_server/start_server.sh
./mapping_server/start_server.sh

# Using Python script
python -m mapping_server.start_server

# Direct gunicorn command
gunicorn mapping_server.app:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8028 \
    --config mapping_server/gunicorn_config.py

# With custom settings
GUNICORN_WORKERS=8 GUNICORN_BIND=0.0.0.0:8028 ./mapping_server/start_server.sh
```

## Test the API

### Using curl

```bash
# Health check
curl http://localhost:8000/health

# Get machine list (GET)
curl "http://localhost:8000/api/v1/user-map/machine-list?email=user@example.com"

# Get machine list (POST)
curl -X POST "http://localhost:8000/api/v1/user-map/machine-list" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com"}'
```

### Using Python requests

```python
import requests

# Health check
response = requests.get("http://localhost:8000/health")
print(response.json())

# Get machine list
response = requests.get(
    "http://localhost:8000/api/v1/user-map/machine-list",
    params={"email": "user@example.com"}
)
print(response.json())
```

### Using the test script

```bash
python -m mapping_server.test_api user@example.com
```

## Interactive API Documentation

Once the server is running, visit:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

These provide interactive documentation where you can test the API directly in your browser.

## Example Response

```json
{
  "code": 200,
  "message": "Success",
  "data": {
    "mapping_status": true,
    "rec_machine_list": [
      {"machine_name": "winner_001", "total_amount": 65.85},
      {"machine_name": "winner_405", "total_amount": 3.0},
      {"machine_name": "winner_416", "total_amount": 1.7}
    ]
  }
}
```

## Troubleshooting

1. **Connection refused**: Make sure the server is running
2. **Database connection error**: Check Neo4j configuration and ensure Neo4j is running
3. **Module not found**: Make sure you're running from the project root directory
4. **Port already in use**: Change the port in `run_server.py` or use a different port

