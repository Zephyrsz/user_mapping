"""
Configuration for Mapping Server.
"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Neo4jConfig:
    """Neo4j database configuration."""
    
    uri: str
    username: str
    password: str
    database: str = "neo4j"
    max_connection_pool_size: int = 50
    connection_timeout: int = 30
    max_transaction_retry_time: int = 15
    
    @classmethod
    def from_env(cls) -> "Neo4jConfig":
        """Load configuration from environment variables."""
        return cls(
            uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            username=os.getenv("NEO4J_USERNAME", "neo4j"),
            password=os.getenv("NEO4J_PASSWORD", "")
        )
    
    @classmethod
    def from_file(cls, file_path: str = "neo4j_db.cfg") -> "Neo4jConfig":
        """
        Load configuration from file.
        
        Supports:
        - Comments starting with # (only at the beginning of line)
        - Values with special characters (#, &, etc.)
        - Quoted values (single or double quotes)
        - Whitespace around = sign
        
        Example:
            NEO4J_URI=bolt://localhost:7687
            NEO4J_PASSWORD=Lb9#Tx7&Pw4KdVzNq3Ys  # Password with # and &
            NEO4J_PASSWORD="Lb9#Tx7&Pw4KdVzNq3Ys"  # Quoted password
        """
        config = {}
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    # Remove leading/trailing whitespace
                    original_line = line
                    line = line.strip()
                    
                    # Skip empty lines
                    if not line:
                        continue
                    
                    # Skip comment lines (lines that start with #)
                    # Note: This only treats lines STARTING with # as comments
                    # Values containing # are preserved (e.g., password with #)
                    if line.startswith('#'):
                        continue
                    
                    # Parse key=value pairs
                    if '=' not in line:
                        continue
                    
                    # Split on first '=' only (in case value contains '=')
                    parts = line.split('=', 1)
                    if len(parts) != 2:
                        continue
                    
                    key = parts[0].strip()
                    value = parts[1].strip()
                    
                    # Remove quotes if present (both single and double)
                    if value:
                        if (value.startswith('"') and value.endswith('"')) or \
                           (value.startswith("'") and value.endswith("'")):
                            value = value[1:-1]
                    
                    config[key] = value
        
        return cls(
            uri=config.get("NEO4J_URI", "bolt://localhost:7687"),
            username=config.get("NEO4J_USERNAME", "neo4j"),
            password=config.get("NEO4J_PASSWORD", "")
        )

