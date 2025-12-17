import logging.config
from config import AppSettings

def setup_logging(settings: AppSettings):

    config_dict = settings.LOG.get_logging_config()
    
    # Apply the configuration to the standard Python logging module
    logging.config.dictConfig(config_dict)

    # Return the root logger for immediate use
    return logging.getLogger()