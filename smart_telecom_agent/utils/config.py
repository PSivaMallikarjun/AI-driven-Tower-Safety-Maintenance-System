# config.py
"""
Application Configuration

This module provides a centralized way to manage application settings.
"""

import os

# Default values (can be overridden by environment variables)
DEFAULT_PROJECT_ID = "default-project-id"
DEFAULT_REGION = "us-central1"
DEFAULT_API_ENDPOINT = "https://api.example.com"
DEFAULT_LOG_LEVEL = "INFO"

def get_config():
    """
    Retrieves the application configuration.  Settings are loaded from
    environment variables if available, otherwise defaults are used.

    Returns:
        dict: A dictionary containing the application's configuration.
    """
    config = {
        "project_id": os.environ.get("PROJECT_ID", DEFAULT_PROJECT_ID),
        "region": os.environ.get("REGION", DEFAULT_REGION),
        "api_endpoint": os.environ.get("API_ENDPOINT", DEFAULT_API_ENDPOINT),
        "log_level": os.environ.get("LOG_LEVEL", DEFAULT_LOG_LEVEL),
        # Add other configuration parameters as needed
    }
    return config

if __name__ == "__main__":
    # Example usage
    conf = get_config()
    print("Configuration:")
    for key, value in conf.items():
        print(f"{key}: {value}")
