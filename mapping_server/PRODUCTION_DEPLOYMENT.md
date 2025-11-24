# Production Deployment Guide

## Gunicorn with Uvicorn Workers

For production deployment, use Gunicorn with Uvicorn workers for better performance and scalability.

## Quick Start

```bash
# Make script executable (first time only)
chmod +x mapping_server/start_server.sh

# Start server
./mapping_server/start_server.sh
```

## Configuration

### Default Settings

- **Workers**: 4 (or CPU cores * 2 + 1)
- **Bind**: 0.0.0.0:8028
- **Worker Class**: uvicorn.workers.UvicornWorker
- **Max Requests**: 1000 per worker (with jitter)
- **Timeout**: 30 seconds
- **Keepalive**: 2 seconds

### Custom Configuration

#### Using Environment Variables

```bash
export GUNICORN_WORKERS=8
export GUNICORN_BIND=0.0.0.0:8028
export GUNICORN_ACCESS_LOG=logs/gunicorn_access.log
export GUNICORN_ERROR_LOG=logs/gunicorn_error.log
export GUNICORN_LOG_LEVEL=info

./mapping_server/start_server.sh
```

#### Using Gunicorn Config File

Edit `mapping_server/gunicorn_config.py` to customize:
- Number of workers
- Bind address
- Logging settings
- Timeout values
- Performance tuning

#### Direct Command

```bash
gunicorn mapping_server.app:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8028 \
    --config mapping_server/gunicorn_config.py \
    --access-logfile logs/gunicorn_access.log \
    --error-logfile logs/gunicorn_error.log \
    --log-level info
```

## Worker Count Recommendation

- **CPU-bound tasks**: Number of CPU cores
- **I/O-bound tasks** (like this API): CPU cores * 2 + 1
- **Default**: 4 workers (good for most cases)

Example:
- 2 CPU cores → 5 workers
- 4 CPU cores → 9 workers
- 8 CPU cores → 17 workers

## Process Management

### Using systemd (Linux)

Create `/etc/systemd/system/mapping-server.service`:

```ini
[Unit]
Description=Mapping Server
After=network.target

[Service]
Type=notify
User=your-user
WorkingDirectory=/path/to/user_mapping
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/gunicorn mapping_server.app:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8028 \
    --config mapping_server/gunicorn_config.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable mapping-server
sudo systemctl start mapping-server
sudo systemctl status mapping-server
```

### Using Supervisor

Create `/etc/supervisor/conf.d/mapping-server.conf`:

```ini
[program:mapping-server]
command=/path/to/venv/bin/gunicorn mapping_server.app:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8028 --config mapping_server/gunicorn_config.py
directory=/path/to/user_mapping
user=your-user
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/path/to/logs/supervisor.log
```

Then:
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start mapping-server
```

## Monitoring

### Health Check

```bash
curl http://localhost:8028/health
```

### Process Monitoring

```bash
# Check Gunicorn processes
ps aux | grep gunicorn

# Check port
netstat -tulpn | grep 8028
# or
lsof -i :8028
```

### Logs

- **Access logs**: `logs/gunicorn_access.log`
- **Error logs**: `logs/gunicorn_error.log`
- **Application logs**: `logs/mapping_server.log`

## Performance Tuning

### Gunicorn Settings

Edit `gunicorn_config.py`:

```python
# Increase workers for more concurrency
workers = 8

# Increase worker connections
worker_connections = 2000

# Adjust timeout for long-running requests
timeout = 60

# Enable preload for faster startup
preload_app = True

# Limit requests per worker (prevents memory leaks)
max_requests = 1000
max_requests_jitter = 50
```

### System Settings

```bash
# Increase file descriptor limit
ulimit -n 65535

# Check current limit
ulimit -n
```

## Reverse Proxy (Nginx)

Example Nginx configuration:

```nginx
upstream mapping_server {
    server 127.0.0.1:8028;
}

server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://mapping_server;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support (if needed)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## Troubleshooting

### Port Already in Use

```bash
# Find process using port 8028
lsof -i :8028
# Kill the process
kill -9 <PID>
```

### Workers Not Starting

- Check Neo4j connection
- Check logs: `logs/gunicorn_error.log`
- Verify config file path

### High Memory Usage

- Reduce number of workers
- Enable `max_requests` to restart workers periodically
- Check for memory leaks in application code

### Slow Performance

- Increase number of workers
- Check Neo4j connection pool settings
- Monitor database query performance
- Check system resources (CPU, memory, disk I/O)

