"""
API models for Mapping Server.
"""

from typing import List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class MachineListResponse(BaseModel):
    """Response model for machine list query by email."""
    
    code: int
    message: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    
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
                },
                "timestamp": "2024-01-01T00:00:00"
            }
        }

