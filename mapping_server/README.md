# Mapping Server

Email to Machine List Query API - A RESTful service to query machine lists from Neo4j graph database.

## Features

- Query all accounts connected to an email address
- Aggregate machine lists from multiple accounts
- Group by machine_name and sum amounts
- Return results sorted by total_amount descending
- RESTful API with FastAPI
- Interactive API documentation (Swagger/OpenAPI)
- Health check endpoint
- **Request/Response logging** with automatic rotation and compression
  - Logs all requests and responses
  - 100MB file size limit
  - Automatic log rotation with compression (like logrotate)
  - Pattern: `mapping_server.log`, `mapping_server.log.1`, `mapping_server.log.2.gz`, etc.

## Installation

```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install fastapi uvicorn gunicorn neo4j pydantic
```

## Configuration

Create a `neo4j_db.cfg` file in the parent directory:

```
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password
```

**Note**: The config parser correctly handles passwords with special characters like `#` and `&`. 
- Lines starting with `#` are treated as comments
- Values containing `#` are preserved correctly
- You can also use quoted values: `NEO4J_PASSWORD="Lb9#Tx7&Pw4KdVzNq3Ys"`

Or set environment variables:
- `NEO4J_URI`
- `NEO4J_USERNAME`
- `NEO4J_PASSWORD`

## Usage

### Start the FastAPI Server

#### Development Mode (Single Worker)

```bash
# Using the run script
python -m mapping_server.run_server

# Or with custom host/port
python -m mapping_server.run_server 0.0.0.0 8080

# Or using uvicorn directly
uvicorn mapping_server.app:app --host 0.0.0.0 --port 8000 --reload
```

#### Production Mode (Gunicorn with Multiple Workers)

```bash
# Using the shell script (recommended)
./mapping_server/start_server.sh

# Or using Python script
python -m mapping_server.start_server

# Or directly with gunicorn
gunicorn mapping_server.app:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8028 \
    --config mapping_server/gunicorn_config.py

# With custom workers and bind address
GUNICORN_WORKERS=8 GUNICORN_BIND=0.0.0.0:8028 ./mapping_server/start_server.sh
```

**Default Production Settings:**
- Workers: 4 (or CPU cores * 2 + 1)
- Bind: 0.0.0.0:8028
- Worker Class: uvicorn.workers.UvicornWorker
- Config: `mapping_server/gunicorn_config.py`

**Environment Variables:**
- `GUNICORN_WORKERS` - Number of worker processes (default: 4)
- `GUNICORN_BIND` - Bind address (default: 0.0.0.0:8028)
- `GUNICORN_ACCESS_LOG` - Access log file (default: logs/gunicorn_access.log)
- `GUNICORN_ERROR_LOG` - Error log file (default: logs/gunicorn_error.log)
- `GUNICORN_LOG_LEVEL` - Log level (default: info)

### API Endpoints

#### 1. Get Machine List (GET)
```bash
curl "http://localhost:8000/api/v1/user-map/machine-list?email=user@example.com"
```

#### 2. Get Machine List (POST)
```bash
curl -X POST "http://localhost:8000/api/v1/user-map/machine-list" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com"}'
```

**Example Response:**
```json
{
  "code": 200,
  "message": "Success",
  "data": {
    "mapping_status": true,
    "rec_machine_list": [
      "winner_406",
      "winner_001",
      "winner_076",
      "winner_301",
      "winner_012",
      "winner_405"
    ]
  }
}
```

**Note:** Machine list is sorted by total_amount descending (highest to lowest), but only machine names are returned in the response.

#### 3. Mock Machine List (GET)
```bash
curl "http://localhost:8000/api/v1/user-map/mock/machine-list?email=user@example.com"
```

**Example Success Response:**
```json
{
  "code": 200,
  "message": "Success",
  "data": {
    "mapping_status": true,
    "rec_machine_list": [
      "winner_405",
      "winner_001",
      "winner_301"
    ]
  }
}
```

**Example Not Found Response:**
```json
{
  "code": 404,
  "message": "Account not found",
  "data": {
    "mapping_status": false,
    "rec_machine_list": []
  }
}
```

#### 4. Mock Machine List (POST)
```bash
curl -X POST "http://localhost:8000/api/v1/user-map/mock/machine-list" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com"}'
```

**Note:** Mock API returns random responses (70% success, 30% not found) with fixed machine list: `["winner_405", "winner_001", "winner_301"]`

#### 5. Health Check
```bash
curl "http://localhost:8000/health"
```

#### 6. API Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Complete cURL Examples

#### Real API Examples

**GET Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/user-map/machine-list?email=user@example.com" \
  -H "Accept: application/json"
```

**POST Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/user-map/machine-list" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{
    "email": "user@example.com"
  }'
```

#### Mock API Examples

**GET Request:**
```bash
curl -X GET "http://localhost:8000/api/v1/user-map/mock/machine-list?email=user@example.com" \
  -H "Accept: application/json"
```

**POST Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/user-map/mock/machine-list" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{
    "email": "user@example.com"
  }'
```

**Pretty-printed JSON Response:**
```bash
curl -X POST "http://localhost:8000/api/v1/user-map/mock/machine-list" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com"}' | python -m json.tool
```

### Python API (Direct Usage)

```python
import asyncio
from mapping_server.api_service import APIService
from mapping_server.config import Neo4jConfig

async def example():
    # Load config
    config = Neo4jConfig.from_file("neo4j_db.cfg")
    
    # Initialize service
    api_service = APIService(config)
    await api_service.initialize()
    
    # Query machine list
    response = await api_service.get_machine_list_by_email("user@example.com")
    
    # Check result
    if response.code == 200:
        print(f"Found {len(response.data['rec_machine_list'])} machines")
        for machine in response.data['rec_machine_list']:
            print(f"{machine['machine_name']}: {machine['total_amount']}")
    elif response.code == 404:
        print("Email not found")
    
    # Cleanup
    await api_service.cleanup()

asyncio.run(example())
```

### Command Line (Direct Query)

```bash
python -m mapping_server.main user@example.com
```

## API Response Format

### Success (200)
```json
{
  "code": 200,
  "message": "Success",
  "data": {
    "mapping_status": true,
    "rec_machine_list": [
      {"machine_name": "winner_001", "total_amount": 65.85},
      {"machine_name": "winner_405", "total_amount": 3.0}
    ]
  }
}
```

### Not Found (404)
```json
{
  "detail": "Account not found"
}
```

### Error (500)
```json
{
  "detail": "Internal server error: ..."
}
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API information |
| GET | `/health` | Health check |
| GET | `/api/v1/user-map/machine-list?email=...` | Get machine list by email |
| POST | `/api/v1/user-map/machine-list` | Get machine list by email (POST) |
| GET | `/api/v1/user-map/mock/machine-list?email=...` | Mock machine list (random responses) |
| GET | `/docs` | Swagger UI documentation |
| GET | `/redoc` | ReDoc documentation |

## Architecture

```
API Service
    ↓
Request/Response Logger (logs all requests and responses)
    ↓
Graph Query Service (find accounts by email)
    ↓
Machine List Parser (parse machine_name:amount pairs)
    ↓
Aggregation Service (group by machine_name, sum amounts)
    ↓
Response Formatter
```

## Logging

The server automatically logs all requests and responses to `logs/mapping_server.log`.

### Log Rotation

- **File size limit**: 100MB per log file
- **Rotation pattern**: 
  - `mapping_server.log` (current)
  - `mapping_server.log.1` (most recent rotated, uncompressed)
  - `mapping_server.log.2.gz` (compressed)
  - `mapping_server.log.3.gz` (compressed)
  - `mapping_server.log.4.gz` (compressed)
  - `mapping_server.log.5.gz` (compressed, oldest)

### Log Format

Each log entry includes:
- Timestamp
- Request ID
- HTTP method and URL
- Client IP address
- Request body (for POST/PUT/PATCH)
- Response status code
- Processing time
- Response body (truncated if > 1000 characters)

### Example Log Entry

```
2024-01-01 12:00:00 - mapping_server.requests - INFO - REQUEST [123456] GET http://localhost:8000/api/v1/user-map/machine-list?email=user@example.com | Client: 127.0.0.1 | Body: N/A
2024-01-01 12:00:00 - mapping_server.requests - INFO - RESPONSE [123456] GET http://localhost:8000/api/v1/user-map/machine-list?email=user@example.com | Status: 200 | Time: 0.123s | Body: {"code":200,"message":"Success",...}
```

### Viewing Logs

```bash
# View current log
tail -f logs/mapping_server.log

# View compressed logs
zcat logs/mapping_server.log.2.gz | less
zcat logs/mapping_server.log.3.gz | less
```

## Files

- `config.py` - Configuration management
- `graph_service.py` - Neo4j connection and query service
- `utils.py` - Machine list parser and aggregator
- `models.py` - API response models
- `api_service.py` - Main API service
- `app.py` - FastAPI application
- `main.py` - Entry point and example usage
- `run_server.py` - Development server runner (uvicorn)
- `start_server.sh` - Production server start script (Gunicorn)
- `start_server.py` - Production server start script (Python)
- `gunicorn_config.py` - Gunicorn configuration

