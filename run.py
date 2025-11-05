"""Main entry point for running the API server with example tasks."""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import example tasks to register them
import example_tasks

# Import and run the API
from api import app
from task_registry import task_registry
from config import API_HOST, API_PORT, API_DEBUG

if __name__ == '__main__':
    print("=" * 60)
    print("Job Queue API Server")
    print("=" * 60)
    print(f"Registered tasks: {', '.join(task_registry.get_task_names())}")
    print(f"Starting server on {API_HOST}:{API_PORT}")
    print("=" * 60)
    app.run(host=API_HOST, port=API_PORT, debug=API_DEBUG)

