"""
Angel One Configuration Management

Handles loading and validation of Angel One API credentials.
Supports loading from environment variables or .env file.
"""

import os
import logging
from dataclasses import dataclass
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class AngelOneConfig:
    """Angel One API configuration."""
    
    api_key: str
    client_code: str
    password: str
    totp_secret: str
    
    # Optional settings
    timeout: int = 30  # API timeout in seconds
    max_retries: int = 3  # Max retry attempts for API calls
    
    @classmethod
    def from_env(cls, env_file: Optional[str] = None) -> 'AngelOneConfig':
        """
        Load configuration from environment variables.
        
        Args:
            env_file: Optional path to .env file. If None, uses bot/.env
            
        Returns:
            AngelOneConfig instance
            
        Raises:
            ValueError: If required credentials are missing
        """
        # Try to load .env file if it exists
        if env_file is None:
            # Default to bot/.env
            bot_dir = Path(__file__).parent.parent
            env_file = bot_dir / '.env'
        
        if Path(env_file).exists():
            cls._load_env_file(env_file)
            logger.info(f"Loaded Angel One config from {env_file}")
        
        # Read from environment variables
        api_key = os.getenv('ANGEL_ONE_API_KEY')
        client_code = os.getenv('ANGEL_ONE_CLIENT_CODE')
        password = os.getenv('ANGEL_ONE_PASSWORD')
        totp_secret = os.getenv('ANGEL_ONE_TOTP_SECRET')
        
        # Validate required fields
        missing = []
        if not api_key:
            missing.append('ANGEL_ONE_API_KEY')
        if not client_code:
            missing.append('ANGEL_ONE_CLIENT_CODE')
        if not password:
            missing.append('ANGEL_ONE_PASSWORD')
        if not totp_secret:
            missing.append('ANGEL_ONE_TOTP_SECRET')
        
        if missing:
            raise ValueError(
                f"Missing required Angel One credentials: {', '.join(missing)}\n"
                f"Please set them in environment variables or .env file"
            )
        
        # Optional settings
        timeout = int(os.getenv('ANGEL_ONE_TIMEOUT', '30'))
        max_retries = int(os.getenv('ANGEL_ONE_MAX_RETRIES', '3'))
        
        logger.info(f"Angel One config loaded for client: {client_code}")
        
        return cls(
            api_key=api_key,
            client_code=client_code,
            password=password,
            totp_secret=totp_secret,
            timeout=timeout,
            max_retries=max_retries
        )
    
    @staticmethod
    def _load_env_file(env_file: str) -> None:
        """Load environment variables from .env file."""
        try:
            with open(env_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    # Skip comments and empty lines
                    if not line or line.startswith('#'):
                        continue
                    
                    # Parse KEY=VALUE
                    if '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        # Remove quotes if present
                        if value.startswith('"') and value.endswith('"'):
                            value = value[1:-1]
                        elif value.startswith("'") and value.endswith("'"):
                            value = value[1:-1]
                        
                        # Only set if not already in environment
                        if key not in os.environ:
                            os.environ[key] = value
        except Exception as e:
            logger.warning(f"Failed to load .env file: {e}")
    
    def validate(self) -> bool:
        """
        Validate configuration values.
        
        Returns:
            True if valid, False otherwise
        """
        if len(self.api_key) < 5:
            logger.error("Invalid API key")
            return False
        
        if len(self.client_code) < 5:
            logger.error("Invalid client code")
            return False
        
        if len(self.totp_secret) < 10:
            logger.error("Invalid TOTP secret")
            return False
        
        if self.timeout < 1:
            logger.error("Timeout must be positive")
            return False
        
        return True
    
    def __repr__(self) -> str:
        """Safe string representation (hides sensitive data)."""
        return (
            f"AngelOneConfig("
            f"client_code={self.client_code}, "
            f"api_key=*****, "
            f"timeout={self.timeout}s)"
        )

