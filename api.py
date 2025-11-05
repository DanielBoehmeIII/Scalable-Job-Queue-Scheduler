"""REST API server for job submission and status checking."""
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
from queue_manager import QueueManager
from task_registry import task_registry
from config import API_HOST, API_PORT, API_DEBUG
import json

app = Flask(__name__)
CORS(app)

queue_manager = QueueManager()


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({'status': 'healthy'}), 200


@app.route('/api/jobs', methods=['POST'])
def submit_job():
    """Submit a new job to the queue.
    
    Request body:
        {
            "task_name": "task_name",
            "payload": {...},
            "queue": "default",
            "priority": 0,
            "scheduled_at": null,
            "max_retries": 3
        }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Request body is required'}), 400
        
        task_name = data.get('task_name')
        if not task_name:
            return jsonify({'error': 'task_name is required'}), 400
        
        payload = data.get('payload', {})
        queue = data.get('queue', 'default')
        priority = data.get('priority', 0)
        scheduled_at = data.get('scheduled_at')
        max_retries = data.get('max_retries', 3)
        
        # Convert scheduled_at from ISO format to timestamp if provided
        if scheduled_at:
            try:
                if isinstance(scheduled_at, str):
                    dt = datetime.fromisoformat(scheduled_at.replace('Z', '+00:00'))
                    scheduled_at = dt.timestamp()
                elif isinstance(scheduled_at, (int, float)):
                    scheduled_at = float(scheduled_at)
                else:
                    return jsonify({'error': 'Invalid scheduled_at format'}), 400
            except ValueError:
                return jsonify({'error': 'Invalid scheduled_at format'}), 400
        
        job_id = queue_manager.submit_job(
            task_name=task_name,
            payload=payload,
            queue=queue,
            priority=priority,
            scheduled_at=scheduled_at,
            max_retries=max_retries
        )
        
        return jsonify({
            'job_id': job_id,
            'status': 'submitted',
            'message': 'Job submitted successfully'
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/jobs/<job_id>', methods=['GET'])
def get_job_status(job_id):
    """Get job status by ID."""
    job = queue_manager.get_job(job_id)
    
    if not job:
        return jsonify({'error': 'Job not found'}), 404
    
    return jsonify(job), 200


@app.route('/api/jobs', methods=['GET'])
def list_jobs():
    """List jobs (with optional status filter).
    
    Query parameters:
        status: Filter by status (pending, processing, completed, failed)
        limit: Maximum number of jobs to return (default: 100)
    """
    status = request.args.get('status')
    limit = int(request.args.get('limit', 100))
    
    if status:
        jobs = queue_manager.get_jobs_by_status(status, limit=limit)
    else:
        # Return recent jobs (simplified - in production use pagination)
        jobs = queue_manager.get_jobs_by_status('completed', limit=limit)
    
    return jsonify({
        'jobs': jobs,
        'count': len(jobs)
    }), 200


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get queue statistics."""
    stats = queue_manager.get_queue_stats()
    return jsonify(stats), 200


@app.route('/api/tasks', methods=['GET'])
def list_tasks():
    """List registered tasks."""
    tasks = task_registry.get_task_names()
    return jsonify({'tasks': tasks}), 200


if __name__ == '__main__':
    print(f"[API] Starting server on {API_HOST}:{API_PORT}")
    app.run(host=API_HOST, port=API_PORT, debug=API_DEBUG)

