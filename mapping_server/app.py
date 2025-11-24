"""
FastAPI application for Mapping Server.
"""

import logging
import time
import json
import random
from contextlib import asynccontextmanager
from typing import Optional, List, Callable

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response
from fastapi.routing import APIRoute
from pydantic import BaseModel, EmailStr, Field

from .api_service import APIService
from .config import Neo4jConfig
from .logging_config import setup_request_logging, get_request_logger

# Setup request/response logging
request_logger = setup_request_logging(
    log_dir="logs",
    max_bytes=100 * 1024 * 1024,  # 100MB
    backup_count=5
)

# Setup general logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Global API service instance
api_service: Optional[APIService] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for FastAPI startup/shutdown."""
    global api_service
    
    # Startup
    logger.info("Starting Mapping Server...")
    try:
        # Load configuration
        config_file = "neo4j_db.cfg"
        try:
            config = Neo4jConfig.from_file(config_file)
            logger.info(f"Loaded configuration from {config_file}")
        except Exception as e:
            logger.warning(f"Failed to load config from file: {e}, using environment variables")
            config = Neo4jConfig.from_env()
        
        # Initialize API service
        api_service = APIService(config)
        if not await api_service.initialize():
            raise RuntimeError("Failed to initialize API service")
        
        logger.info("✓ Mapping Server started successfully")
        
    except Exception as e:
        logger.error(f"Failed to start Mapping Server: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Mapping Server...")
    if api_service:
        await api_service.cleanup()
    logger.info("✓ Mapping Server shut down")


# Create FastAPI app
app = FastAPI(
    title="Mapping Server",
    description="Email to Machine List Query API",
    version="1.0.0",
    lifespan=lifespan
)


# Request/Response logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next: Callable):
    """Log all requests and responses."""
    start_time = time.time()
    
    # Get request details
    request_id = id(request)
    method = request.method
    url = str(request.url)
    client_ip = request.client.host if request.client else "unknown"
    
    # Get request body if available
    request_body = None
    if request.method in ["POST", "PUT", "PATCH"]:
        try:
            body = await request.body()
            if body:
                request_body = body.decode('utf-8')
                # Re-create request with body for downstream processing
                async def receive():
                    return {"type": "http.request", "body": body}
                request._receive = receive
        except Exception:
            pass
    
    # Log request
    request_logger.info(
        f"REQUEST [{request_id}] {method} {url} | "
        f"Client: {client_ip} | "
        f"Body: {request_body if request_body else 'N/A'}"
    )
    
    # Process request
    try:
        response = await call_next(request)
        
        # Calculate processing time
        process_time = time.time() - start_time
        
        # Get response details
        status_code = response.status_code
        
        # Capture response body for logging
        response_body = None
        try:
            # Read response body
            response_body_bytes = b""
            async for chunk in response.body_iterator:
                response_body_bytes += chunk
            
            if response_body_bytes:
                try:
                    response_body = response_body_bytes.decode('utf-8')
                    # Truncate if too long
                    if len(response_body) > 1000:
                        response_body = response_body[:1000] + "... (truncated)"
                except UnicodeDecodeError:
                    response_body = f"<binary_data_{len(response_body_bytes)}_bytes>"
            
            # Re-create response with the body we just read
            from fastapi.responses import Response
            response = Response(
                content=response_body_bytes,
                status_code=status_code,
                headers=dict(response.headers),
                media_type=response.media_type
            )
        except Exception as e:
            # If we can't read the body, just log a note
            response_body = f"<unable_to_read: {str(e)}>"
        
        # Log response
        body_log = response_body if response_body else 'N/A'
        request_logger.info(
            f"RESPONSE [{request_id}] {method} {url} | "
            f"Status: {status_code} | "
            f"Time: {process_time:.3f}s | "
            f"Body: {body_log}"
        )
        
        # Add processing time header
        response.headers["X-Process-Time"] = str(process_time)
        
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        request_logger.error(
            f"ERROR [{request_id}] {method} {url} | "
            f"Time: {process_time:.3f}s | "
            f"Error: {str(e)}",
            exc_info=True
        )
        raise


# Request/Response Models
class MachineListRequest(BaseModel):
    """Request model for machine list query."""
    email: EmailStr = Field(..., description="Email address to query")


class MachineItem(BaseModel):
    """Machine item in response."""
    machine_name: str = Field(..., description="Machine name")
    total_amount: float = Field(..., description="Total aggregated amount")


class MachineListData(BaseModel):
    """Data section of machine list response."""
    mapping_status: bool = Field(..., description="Whether mapping was successful")
    rec_machine_list: List[MachineItem] = Field(..., description="List of machines with aggregated amounts")


class MachineListResponse(BaseModel):
    """Response model for machine list query."""
    code: int = Field(..., description="HTTP status code")
    message: str = Field(..., description="Response message")
    data: MachineListData = Field(..., description="Response data")
    
    class Config:
        json_schema_extra = {
            "example": {
                "code": 200,
                "message": "Success",
                "data": {
                    "mapping_status": True,
                    "rec_machine_list": [
                        {"machine_name": "winner_001", "total_amount": 65.85},
                        {"machine_name": "winner_405", "total_amount": 3.0}
                    ]
                }
            }
        }


# Health Check Endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    global api_service
    
    if api_service and api_service.initialized:
        # Test database connection
        db_connected = await api_service.graph_manager.test_connection()
        return {
            "status": "healthy" if db_connected else "degraded",
            "database_connected": db_connected,
            "service_initialized": True
        }
    else:
        return {
            "status": "unhealthy",
            "database_connected": False,
            "service_initialized": False
        }


# Main API Endpoint
@app.get(
    "/api/v1/user-map/machine-list",
    tags=["Machine List"],
    summary="Get machine list by email",
    description="Query all accounts connected to an email and return aggregated machine list (sorted by total_amount desc)"
)
async def get_machine_list_by_email(
    email: str = Query(..., description="Email address to query", example="user@example.com")
):
    """
    Get machine list for all accounts connected to an email.
    
    - **email**: Email address to query
    - Returns aggregated machine list with total amounts, sorted by total_amount descending
    """
    global api_service
    
    if not api_service or not api_service.initialized:
        raise HTTPException(
            status_code=503,
            detail="Service not initialized"
        )
    
    try:
        # Query machine list
        response = await api_service.get_machine_list_by_email(email)
        
        # Convert to FastAPI response format
        if response.code == 200:
            # Extract machine names from aggregated list (already sorted by total_amount desc)
            # Return simple string array format like mock API
            machine_names = [
                item["machine_name"] 
                for item in response.data["rec_machine_list"]
            ]
            
            return {
                "code": 200,
                "message": "Success",
                "data": {
                    "mapping_status": True,
                    "rec_machine_list": machine_names
                }
            }
        elif response.code == 404:
            return {
                "code": 404,
                "message": "Account not found",
                "data": {
                    "mapping_status": False,
                    "rec_machine_list": []
                }
            }
        else:
            raise HTTPException(
                status_code=response.code,
                detail=response.message
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing request for email {email}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


# Alternative POST endpoint
@app.post(
    "/api/v1/user-map/machine-list",
    tags=["Machine List"],
    summary="Get machine list by email (POST)",
    description="Query all accounts connected to an email and return aggregated machine list (POST method, sorted by total_amount desc)"
)
async def get_machine_list_by_email_post(request: MachineListRequest):
    """
    Get machine list for all accounts connected to an email (POST method).
    
    - **email**: Email address to query
    - Returns aggregated machine list with total amounts, sorted by total_amount descending
    """
    return await get_machine_list_by_email(email=request.email)


# Mock API Endpoint (GET)
@app.get(
    "/api/v1/user-map/mock/machine-list",
    tags=["Mock API"],
    summary="Mock machine list by email (GET)",
    description="Mock endpoint that returns random responses with fixed machine list data"
)
async def get_mock_machine_list_by_email(
    email: str = Query(..., description="Email address to query", example="user@example.com")
):
    """
    Mock endpoint that returns random responses (GET method).
    
    - **email**: Email address to query (not actually used, just for consistency)
    - Returns either success (200) with fixed machine list or not found (404)
    - Success rate: ~70% (random)
    - Returns simple string array format (not objects with total_amount)
    """
    return await _get_mock_response(email)


# Mock API Endpoint (POST)
@app.post(
    "/api/v1/user-map/mock/machine-list",
    tags=["Mock API"],
    summary="Mock machine list by email (POST)",
    description="Mock endpoint that returns random responses with fixed machine list data (POST method)"
)
async def post_mock_machine_list_by_email(request: MachineListRequest):
    """
    Mock endpoint that returns random responses (POST method).
    
    - **email**: Email address to query (not actually used, just for consistency)
    - Returns either success (200) with fixed machine list or not found (404)
    - Success rate: ~70% (random)
    - Returns simple string array format (not objects with total_amount)
    """
    return await _get_mock_response(request.email)


async def _get_mock_response(email: str):
    """Internal function to generate mock response."""
    # Fixed machine list for success response (as strings, not objects)
    fixed_machine_list = ["winner_405", "winner_001", "winner_301"]
    
    # Randomly decide success or not found (~70% success rate)
    is_success = random.random() < 0.7
    
    if is_success:
        # Return success response with fixed machine list (simple string format)
        return {
            "code": 200,
            "message": "Success",
            "data": {
                "mapping_status": True,
                "rec_machine_list": fixed_machine_list
            }
        }
    else:
        # Return not found response
        return {
            "code": 404,
            "message": "Account not found",
            "data": {
                "mapping_status": False,
                "rec_machine_list": []
            }
        }


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Mapping Server",
        "version": "1.0.0",
        "description": "Email to Machine List Query API",
        "endpoints": {
            "health": "/health",
            "machine_list_get": "/api/v1/user-map/machine-list?email=user@example.com",
            "machine_list_post": "/api/v1/user-map/machine-list",
            "mock_machine_list": "/api/v1/user-map/mock/machine-list?email=user@example.com",
            "docs": "/docs",
            "redoc": "/redoc"
        }
    }

