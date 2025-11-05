# Scalable Job Queue & Scheduler

A distributed task queue system similar to Celery or Sidekiq, built with Python, Flask, and Redis. This system provides a scalable solution for processing background jobs with support for retries, scheduling, and exponential backoff.

## Features

- ✅ **REST API** for submitting jobs with JSON payloads
- ✅ **Redis-based queue** for storing and managing pending tasks
- ✅ **Worker processes** that pull jobs, execute Python functions, and report status
- ✅ **Retry mechanism** with exponential backoff
- ✅ **Job scheduling** for delayed execution
- ✅ **Priority queues** for task prioritization
- ✅ **Web dashboard** for monitoring job status and metrics in real-time

## Architecture

```
┌─────────────┐
│   Client    │
│  (REST API) │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  API Server │
│   (Flask)   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    Redis    │
│   (Queue)   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Workers   │
│  (Python)   │
└─────────────┘
```

## Installation

### Prerequisites

- Python 3.8+
- Redis server

### Setup

1. Clone the repository:
```bash
cd "Scalable Job Queue & Scheduler"
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Start Redis server:
```bash
redis-server
```

4. (Optional) Create a `.env` file for configuration:
```env
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
API_PORT=5000
DASHBOARD_PORT=8080
WORKER_CONCURRENCY=4
MAX_RETRIES=3
```

## Usage

### 1. Start the API Server

```bash
python run.py
```

The API server will start on `http://localhost:5000`

### 2. Start Worker Processes

In separate terminal windows:

```bash
# Start a worker for the default queue
python worker.py

# Start a worker for a specific queue
python worker.py --queue priority

# Start a worker with custom concurrency
python worker.py --concurrency 8
```

### 3. Start the Dashboard

```bash
python dashboard.py
```

The dashboard will be available at `http://localhost:8080`

### 4. Submit Jobs via API

#### Submit a simple job:
```bash
curl -X POST http://localhost:5000/api/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "task_name": "send_email",
    "payload": {
      "to": "user@example.com",
      "subject": "Hello",
      "body": "Test message"
    }
  }'
```

#### Submit a job with priority:
```bash
curl -X POST http://localhost:5000/api/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "task_name": "process_image",
    "payload": {"image_url": "https://example.com/img.jpg"},
    "priority": 10,
    "queue": "priority"
  }'
```

#### Submit a scheduled job:
```bash
curl -X POST http://localhost:5000/api/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "task_name": "generate_report",
    "payload": {"report_type": "sales"},
    "scheduled_at": "2024-01-01T12:00:00Z"
  }'
```

### 5. Check Job Status

```bash
# Get job status
curl http://localhost:5000/api/jobs/{job_id}

# Get queue statistics
curl http://localhost:5000/api/stats

# List all jobs
curl http://localhost:5000/api/jobs

# List jobs by status
curl http://localhost:5000/api/jobs?status=completed
```

## API Endpoints

### `POST /api/jobs`
Submit a new job to the queue.

**Request Body:**
```json
{
  "task_name": "task_name",
  "payload": {},
  "queue": "default",
  "priority": 0,
  "scheduled_at": null,
  "max_retries": 3
}
```

**Response:**
```json
{
  "job_id": "uuid",
  "status": "submitted",
  "message": "Job submitted successfully"
}
```

### `GET /api/jobs/<job_id>`
Get job status by ID.

### `GET /api/jobs`
List jobs with optional status filter.

**Query Parameters:**
- `status`: Filter by status (pending, processing, completed, failed)
- `limit`: Maximum number of jobs (default: 100)

### `GET /api/stats`
Get queue statistics.

### `GET /api/tasks`
List registered task names.

### `GET /health`
Health check endpoint.

## Creating Custom Tasks

Create your own task functions by registering them with the task registry:

```python
from task_registry import task_registry

@task_registry.register('my_task')
def my_task(payload):
    """Your custom task function."""
    # Process the payload
    result = do_something(payload)
    return result
```

Tasks can accept:
- A single dictionary argument (payload)
- Keyword arguments unpacked from the payload
- No arguments

## Retry Mechanism

Jobs automatically retry on failure with exponential backoff:

- Base delay: 1 second
- Maximum delay: 300 seconds (5 minutes)
- Formula: `delay = min(base_delay * (2 ^ retry_count), max_delay)`

Example:
- Retry 1: 1 second delay
- Retry 2: 2 seconds delay
- Retry 3: 4 seconds delay
- Retry 4: 8 seconds delay
- etc.

## Scheduling

Jobs can be scheduled for future execution by providing a `scheduled_at` timestamp:

```python
# ISO format string
scheduled_at = "2024-01-01T12:00:00Z"

# Unix timestamp
scheduled_at = 1704110400
```

## Monitoring

The web dashboard provides:
- Real-time queue statistics
- Job status monitoring
- Filtering by job status
- Auto-refresh every 5 seconds

Access the dashboard at `http://localhost:8080`

## Configuration

Configuration options are available in `config.py` and can be overridden via environment variables:

- `REDIS_HOST`: Redis server host (default: localhost)
- `REDIS_PORT`: Redis server port (default: 6379)
- `API_PORT`: API server port (default: 5000)
- `DASHBOARD_PORT`: Dashboard port (default: 8080)
- `WORKER_CONCURRENCY`: Number of concurrent workers (default: 4)
- `MAX_RETRIES`: Maximum retry attempts (default: 3)
- `RETRY_DELAY_BASE`: Base retry delay in seconds (default: 1)
- `RETRY_DELAY_MAX`: Maximum retry delay in seconds (default: 300)

## Example Tasks

The system includes several example tasks in `example_tasks.py`:

- `send_email`: Simulates sending an email
- `process_image`: Simulates image processing
- `generate_report`: Simulates report generation
- `failing_task`: Always fails (for testing retries)
- `slow_task`: Takes a long time to complete

## Production Considerations

For production deployments, consider:

1. **Process Management**: Use a process manager like Supervisor or systemd
2. **Scaling**: Run multiple worker processes on different machines
3. **Monitoring**: Integrate with monitoring tools (Prometheus, Grafana)
4. **Error Handling**: Implement dead letter queues for permanently failed jobs
5. **Security**: Add authentication/authorization to the API
6. **Persistence**: Consider job persistence beyond Redis memory limits
7. **Load Balancing**: Use a load balancer for multiple API instances

## License

This project is open source and available for use.

