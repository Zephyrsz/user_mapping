"""
API Service for Mapping Server.
"""

import logging
from typing import Optional

from .config import Neo4jConfig
from .graph_service import GraphDataManager, GraphQueryService
from .utils import aggregate_machine_lists
from .models import MachineListResponse

logger = logging.getLogger(__name__)


class APIService:
    """Main API service for machine list queries."""
    
    def __init__(self, config: Optional[Neo4jConfig] = None):
        self.config = config or Neo4jConfig.from_file()
        self.graph_manager = None
        self.graph_query_service = None
        self.initialized = False
    
    async def initialize(self) -> bool:
        """Initialize all services and connections."""
        try:
            logger.info("Initializing API Service...")
            
            # Initialize graph manager
            self.graph_manager = GraphDataManager(self.config)
            await self.graph_manager.connect()
            logger.info("✓ Connected to Neo4j")
            
            # Initialize graph query service
            self.graph_query_service = GraphQueryService(self.graph_manager)
            logger.info("✓ Graph query service initialized")
            
            self.initialized = True
            logger.info("✓ API Service initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize API Service: {e}")
            self.initialized = False
            return False
    
    async def cleanup(self):
        """Clean up resources."""
        if self.graph_manager:
            await self.graph_manager.disconnect()
            logger.info("✓ Neo4j connection closed")
    
    async def get_machine_list_by_email(self, email: str) -> MachineListResponse:
        """
        Get machine list for all accounts connected to an email.
        
        Args:
            email: Email address to query
            
        Returns:
            MachineListResponse with code 200 (success) or 404 (not found)
        """
        if not self.initialized or not self.graph_query_service:
            return MachineListResponse(
                code=500,
                message="Service not initialized",
                data={
                    "mapping_status": False,
                    "rec_machine_list": []
                }
            )
        
        try:
            logger.info(f"Querying machine list for email: {email}")
            
            # Query accounts by email
            accounts = await self.graph_query_service.get_accounts_by_email(email)
            
            # If no accounts found, return 404
            if not accounts:
                logger.info(f"No accounts found for email: {email}")
                return MachineListResponse(
                    code=404,
                    message="Account not found",
                    data={
                        "mapping_status": False,
                        "rec_machine_list": []
                    }
                )
            
            # Aggregate machine lists from all accounts
            machine_list = aggregate_machine_lists(accounts)
            
            logger.info(f"Found {len(machine_list)} unique machines for email: {email}")
            
            return MachineListResponse(
                code=200,
                message="Success",
                data={
                    "mapping_status": True,
                    "rec_machine_list": machine_list
                }
            )
            
        except Exception as e:
            logger.error(f"Error getting machine list for email {email}: {e}")
            return MachineListResponse(
                code=500,
                message=f"Internal server error: {str(e)}",
                data={
                    "mapping_status": False,
                    "rec_machine_list": []
                }
            )

