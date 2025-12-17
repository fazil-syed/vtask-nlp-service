from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# -----------------
# 1. Logging Model
# -----------------

class LoggingSettings(BaseSettings):
    """Logging specific settings."""
    
    # We use Literal for type safety; only these values are allowed.
    LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", 
        description="The minimum level to log."
    )
    
    FORMAT: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Standard Python logging format string."
    )
    
    # This configuration dictionary will be used directly by logging.config.dictConfig()
    def get_logging_config(self) -> dict:
        return {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'standard': {
                    'format': self.FORMAT,
                    'datefmt': '%Y-%m-%d %H:%M:%S'
                },
            },
            'handlers': {
                'console': {
                    'class': 'logging.StreamHandler',
                    'formatter': 'standard',
                    'level': self.LEVEL,
                    'stream': 'ext://sys.stdout',
                },
            },
            'root': {
                'handlers': ['console'],
                'level': self.LEVEL,
            },
        }

# -----------------
# 2. Application Model
# -----------------

class AppSettings(BaseSettings):
    """General application settings."""
    
    # Configuration for pydantic-settings: read from .env file and environment variables
    model_config = SettingsConfigDict(
        env_prefix="APP_" 
    )

    HOST: str = Field(default="[::]", description="gRPC server host address.")
    PORT: int = Field(default=50051, description="gRPC server port.")

    # Nested logging config using Pydantic's standard nesting
    LOG: LoggingSettings = LoggingSettings()