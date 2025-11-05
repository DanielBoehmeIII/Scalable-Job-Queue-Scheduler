"""Configuration settings for the job queue system."""
import os
from dotenv import load_dotenv

load_dotenv()

# Redis Configuration
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
REDIS_DB = int(os.getenv('REDIS_DB', 0))
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', None)

# API Configuration
API_HOST = os.getenv('API_HOST', '0.0.0.0')
API_PORT = int(os.getenv('API_PORT', 5000))
API_DEBUG = os.getenv('API_DEBUG', 'False').lower() == 'true'

# Worker Configuration
WORKER_CONCURRENCY = int(os.getenv('WORKER_CONCURRENCY', 4))
WORKER_PREFETCH = int(os.getenv('WORKER_PREFETCH', 10))
WORKER_TIMEOUT = int(os.getenv('WORKER_TIMEOUT', 300))

# Retry Configuration
MAX_RETRIES = int(os.getenv('MAX_RETRIES', 3))
RETRY_DELAY_BASE = int(os.getenv('RETRY_DELAY_BASE', 1))  # Base delay in seconds
RETRY_DELAY_MAX = int(os.getenv('RETRY_DELAY_MAX', 300))  # Max delay in seconds

# Queue Names
QUEUE_DEFAULT = 'default'
QUEUE_PRIORITY = 'priority'
QUEUE_SCHEDULED = 'scheduled'
QUEUE_FAILED = 'failed'

# Dashboard Configuration
DASHBOARD_HOST = os.getenv('DASHBOARD_HOST', '0.0.0.0')
DASHBOARD_PORT = int(os.getenv('DASHBOARD_PORT', 8080))

