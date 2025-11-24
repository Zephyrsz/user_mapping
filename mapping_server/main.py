"""
Main entry point for Mapping Server.
Example usage and testing.
"""

import asyncio
import logging
import sys
from pathlib import Path

from .api_service import APIService
from .config import Neo4jConfig

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def main():
    """Main function for testing the API."""
    
    # Load configuration
    config_file = Path(__file__).parent.parent / "neo4j_db.cfg"
    config = Neo4jConfig.from_file(str(config_file)) if config_file.exists() else Neo4jConfig.from_env()
    
    # Initialize API service
    api_service = APIService(config)
    
    try:
        # Initialize
        if not await api_service.initialize():
            logger.error("Failed to initialize API service")
            return
        
        # Example usage
        if len(sys.argv) > 1:
            email = sys.argv[1]
        else:
            email = input("Enter email address to query: ").strip()
        
        if not email:
            logger.error("Email address is required")
            return
        
        # Query machine list
        response = await api_service.get_machine_list_by_email(email)
        
        # Print results
        print(f"\n{'='*60}")
        print(f"Query Result for: {email}")
        print(f"{'='*60}")
        print(f"Code: {response.code}")
        print(f"Message: {response.message}")
        print(f"Mapping Status: {response.data['mapping_status']}")
        print(f"\nMachine List ({len(response.data['rec_machine_list'])} machines):")
        print("-" * 60)
        
        if response.data['rec_machine_list']:
            for machine in response.data['rec_machine_list']:
                print(f"  {machine['machine_name']:30s} {machine['total_amount']:>15.2f}")
        else:
            print("  (empty)")
        
        print(f"{'='*60}\n")
        
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
    finally:
        # Cleanup
        await api_service.cleanup()


if __name__ == "__main__":
    asyncio.run(main())

