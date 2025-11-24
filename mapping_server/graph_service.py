"""
Graph query service for Neo4j operations.
"""

import logging
from typing import List, Dict

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, AuthError

from .config import Neo4jConfig

logger = logging.getLogger(__name__)


class GraphDatabaseError(Exception):
    """Raised when graph database operations fail."""
    pass


class GraphDataManager:
    """Manages Neo4j graph database connection."""
    
    def __init__(self, config: Neo4jConfig):
        self.config = config
        self.driver = None
    
    async def connect(self) -> bool:
        """Establish connection to Neo4j database."""
        try:
            self.driver = GraphDatabase.driver(
                self.config.uri,
                auth=(self.config.username, self.config.password),
                max_connection_pool_size=self.config.max_connection_pool_size,
                connection_timeout=self.config.connection_timeout,
                max_transaction_retry_time=self.config.max_transaction_retry_time
            )
            
            # Test connection
            with self.driver.session() as session:
                result = session.run("RETURN 1 as test")
                result.single()
            
            logger.info(f"Connected to Neo4j database: {self.config.uri}")
            return True
            
        except (ServiceUnavailable, AuthError) as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise GraphDatabaseError(f"Neo4j connection failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error connecting to Neo4j: {e}")
            raise GraphDatabaseError(f"Connection error: {e}")
    
    async def disconnect(self):
        """Close Neo4j connection."""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j connection closed")
    
    async def test_connection(self) -> bool:
        """Test database connection."""
        try:
            with self.driver.session() as session:
                result = session.run("RETURN 1 as test")
                result.single()
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False


class GraphQueryService:
    """Service for querying the Neo4j graph database."""
    
    def __init__(self, graph_manager: GraphDataManager):
        self.graph_manager = graph_manager
    
    async def get_accounts_by_email(self, email: str) -> List[Dict]:
        """
        Get all accounts connected to a given email.
        
        Args:
            email: Email address to search for
            
        Returns:
            List of dictionaries with account_id and machine_list
        """
        if not self.graph_manager or not self.graph_manager.driver:
            raise ValueError("Graph manager not initialized or not connected")
        
        try:
            with self.graph_manager.driver.session() as session:
                query = """
                MATCH (e:email {email: $email})<-[:HAS_EMAIL]-(a:account)
                RETURN a.account_id, a.machine_list
                """
                
                result = session.run(query, email=email)
                accounts = []
                
                for record in result:
                    accounts.append({
                        "account_id": record["a.account_id"],
                        "machine_list": record.get("a.machine_list", "")
                    })
                
                logger.info(f"Found {len(accounts)} accounts for email: {email}")
                return accounts
                
        except Exception as e:
            logger.error(f"Error querying accounts by email {email}: {e}")
            raise GraphDatabaseError(f"Query failed: {e}")

