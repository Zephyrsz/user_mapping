"""
Logging configuration for Mapping Server.
"""

import logging
import gzip
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


class CompressedRotatingFileHandler(RotatingFileHandler):
    """
    Rotating file handler that compresses old log files.
    Similar to logrotate behavior: current.log, current.log.1, current.log.2.gz, etc.
    """
    
    def __init__(self, filename, mode='a', maxBytes=0, backupCount=0, encoding=None, delay=False):
        # Create logs directory if it doesn't exist
        log_dir = Path(filename).parent
        log_dir.mkdir(parents=True, exist_ok=True)
        
        super().__init__(filename, mode, maxBytes, backupCount, encoding, delay)
        self.baseFilename = str(Path(filename).absolute())
    
    def doRollover(self):
        """
        Do a rollover, compressing old log files.
        Pattern: mapping_server.log, mapping_server.log.1, mapping_server.log.2.gz, mapping_server.log.3.gz, ...
        """
        if self.stream:
            self.stream.close()
            self.stream = None
        
        # Rotate existing files backwards (from oldest to newest)
        # Start from backupCount-1 down to 2 (skip 1, which will be created from current log)
        for i in range(self.backupCount - 1, 1, -1):
            # Handle compressed files (.gz)
            sfn_gz = f"{self.baseFilename}.{i}.gz"
            dfn_gz = f"{self.baseFilename}.{i + 1}.gz"
            
            if os.path.exists(sfn_gz):
                if os.path.exists(dfn_gz):
                    os.remove(dfn_gz)
                os.rename(sfn_gz, dfn_gz)
        
        # Handle log.2: compress it to log.2.gz if it exists
        log_2 = f"{self.baseFilename}.2"
        log_2_gz = f"{log_2}.gz"
        if os.path.exists(log_2):
            # Compress log.2 to log.2.gz
            if os.path.exists(log_2_gz):
                os.remove(log_2_gz)
            with open(log_2, 'rb') as f_in:
                with gzip.open(log_2_gz, 'wb') as f_out:
                    f_out.writelines(f_in)
            os.remove(log_2)
        
        # Rename current log to log.1
        dfn = f"{self.baseFilename}.1"
        if os.path.exists(dfn):
            # If log.1 exists, move it to log.2 (will be compressed in next rotation)
            if os.path.exists(log_2):
                os.remove(log_2)
            os.rename(dfn, log_2)
        
        # Rename current log file to log.1
        if os.path.exists(self.baseFilename):
            os.rename(self.baseFilename, dfn)
        
        # Open new log file
        if not self.delay:
            self.stream = self._open()


def setup_request_logging(log_dir: str = "logs", max_bytes: int = 100 * 1024 * 1024, backup_count: int = 5):
    """
    Setup request/response logging with rotation and compression.
    
    Args:
        log_dir: Directory to store log files
        max_bytes: Maximum log file size in bytes (default: 100MB)
        backup_count: Number of backup files to keep (default: 5)
    """
    log_dir_path = Path(log_dir)
    log_dir_path.mkdir(parents=True, exist_ok=True)
    
    # Request/Response logger
    request_logger = logging.getLogger("mapping_server.requests")
    request_logger.setLevel(logging.INFO)
    request_logger.propagate = False
    
    # Remove existing handlers
    request_logger.handlers.clear()
    
    # Create rotating file handler with compression
    log_file = log_dir_path / "mapping_server.log"
    handler = CompressedRotatingFileHandler(
        filename=str(log_file),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    
    request_logger.addHandler(handler)
    
    # Also add console handler for development
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    request_logger.addHandler(console_handler)
    
    return request_logger


def get_request_logger() -> logging.Logger:
    """Get the request logger instance."""
    return logging.getLogger("mapping_server.requests")

