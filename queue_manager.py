"""Redis-based queue manager for job storage and retrieval."""
import json
import time
import uuid
from datetime import datetime
from typing import Dict, Optional, List
import redis
from config import (
    REDIS_HOST, REDIS_PORT, REDIS_DB, REDIS_PASSWORD,
    QUEUE_DEFAULT, QUEUE_PRIORITY, QUEUE_SCHEDULED, QUEUE_FAILED
)


class QueueManager:
    """Manages job queues using Redis."""
    
    def __init__(self):
        self.redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            password=REDIS_PASSWORD,
            decode_responses=True
        )
    
    def _get_queue_key(self, queue_name: str) -> str:
        """Get Redis key for a queue."""
        return f"queue:{queue_name}"
    
    def _get_job_key(self, job_id: str) -> str:
        """Get Redis key for a job."""
        return f"job:{job_id}"
    
    def _get_stats_key(self) -> str:
        """Get Redis key for statistics."""
        return "queue:stats"
    
    def submit_job(
        self,
        task_name: str,
        payload: Dict,
        queue: str = QUEUE_DEFAULT,
        priority: int = 0,
        scheduled_at: Optional[float] = None,
        max_retries: int = 3
    ) -> str:
        """Submit a job to the queue.
        
        Args:
            task_name: Name of the task function to execute
            payload: JSON-serializable payload for the task
            queue: Queue name (default, priority, etc.)
            priority: Priority level (higher = more priority)
            scheduled_at: Unix timestamp for scheduled execution
            max_retries: Maximum number of retries on failure
            
        Returns:
            Job ID
        """
        job_id = str(uuid.uuid4())
        job_data = {
            'id': job_id,
            'task_name': task_name,
            'payload': payload,
            'status': 'pending',
            'queue': queue,
            'priority': priority,
            'max_retries': max_retries,
            'retry_count': 0,
            'created_at': datetime.utcnow().isoformat(),
            'scheduled_at': scheduled_at,
            'started_at': None,
            'completed_at': None,
            'error': None,
            'result': None
        }
        
        # Store job data
        job_key = self._get_job_key(job_id)
        self.redis_client.setex(
            job_key,
            86400 * 7,  # Keep jobs for 7 days
            json.dumps(job_data)
        )
        
        # Add to appropriate queue
        if scheduled_at and scheduled_at > time.time():
            # Scheduled job
            queue_key = self._get_queue_key(QUEUE_SCHEDULED)
            self.redis_client.zadd(queue_key, {job_id: scheduled_at})
        else:
            # Immediate job
            queue_key = self._get_queue_key(queue)
            # Use priority score (higher priority = higher score)
            score = priority * 1000000 + time.time()
            self.redis_client.zadd(queue_key, {job_id: score})
        
        # Update statistics
        self._increment_stat('jobs_submitted')
        
        return job_id
    
    def get_job(self, job_id: str) -> Optional[Dict]:
        """Get job data by ID."""
        job_key = self._get_job_key(job_id)
        data = self.redis_client.get(job_key)
        if data:
            return json.loads(data)
        return None
    
    def pull_job(self, queue: str = QUEUE_DEFAULT) -> Optional[Dict]:
        """Pull a job from the queue (FIFO with priority).
        
        Args:
            queue: Queue name to pull from
            
        Returns:
            Job data or None if queue is empty
        """
        # Check scheduled jobs first
        scheduled_key = self._get_queue_key(QUEUE_SCHEDULED)
        now = time.time()
        
        # Get jobs that are ready to run
        ready_jobs = self.redis_client.zrangebyscore(
            scheduled_key, 0, now, start=0, num=1
        )
        
        if ready_jobs:
            job_id = ready_jobs[0]
            self.redis_client.zrem(scheduled_key, job_id)
            # Move to default queue for execution
            queue_key = self._get_queue_key(queue)
            score = time.time()
            self.redis_client.zadd(queue_key, {job_id: score})
        
        # Pull from requested queue
        queue_key = self._get_queue_key(queue)
        # Get highest priority job (highest score)
        job_ids = self.redis_client.zrevrange(queue_key, 0, 0)
        
        if not job_ids:
            return None
        
        job_id = job_ids[0]
        self.redis_client.zrem(queue_key, job_id)
        
        job_data = self.get_job(job_id)
        if job_data:
            job_data['status'] = 'processing'
            job_data['started_at'] = datetime.utcnow().isoformat()
            job_key = self._get_job_key(job_id)
            self.redis_client.setex(
                job_key,
                86400 * 7,
                json.dumps(job_data)
            )
            self._increment_stat('jobs_processing')
        
        return job_data
    
    def update_job_status(
        self,
        job_id: str,
        status: str,
        result: Optional[Dict] = None,
        error: Optional[str] = None
    ):
        """Update job status."""
        job_data = self.get_job(job_id)
        if not job_data:
            return
        
        job_data['status'] = status
        if result is not None:
            job_data['result'] = result
        if error is not None:
            job_data['error'] = error
        
        if status == 'completed':
            job_data['completed_at'] = datetime.utcnow().isoformat()
            self._increment_stat('jobs_completed')
        elif status == 'failed':
            job_data['completed_at'] = datetime.utcnow().isoformat()
            self._increment_stat('jobs_failed')
        
        job_key = self._get_job_key(job_id)
        self.redis_client.setex(
            job_key,
            86400 * 7,
            json.dumps(job_data)
        )
    
    def retry_job(self, job_id: str, delay: float = 0):
        """Retry a failed job after a delay."""
        job_data = self.get_job(job_id)
        if not job_data:
            return
        
        job_data['retry_count'] = job_data.get('retry_count', 0) + 1
        job_data['status'] = 'pending'
        job_data['error'] = None
        
        # Update job data
        job_key = self._get_job_key(job_id)
        self.redis_client.setex(
            job_key,
            86400 * 7,
            json.dumps(job_data)
        )
        
        # Re-queue with delay
        if delay > 0:
            scheduled_at = time.time() + delay
            queue_key = self._get_queue_key(QUEUE_SCHEDULED)
            self.redis_client.zadd(queue_key, {job_id: scheduled_at})
        else:
            queue_key = self._get_queue_key(job_data.get('queue', QUEUE_DEFAULT))
            score = time.time()
            self.redis_client.zadd(queue_key, {job_id: score})
        
        self._increment_stat('jobs_retried')
    
    def get_queue_stats(self) -> Dict:
        """Get statistics about queues."""
        stats = {
            'pending': {},
            'scheduled': 0,
            'processing': 0,
            'completed': 0,
            'failed': 0
        }
        
        # Count pending jobs in each queue
        for queue_name in [QUEUE_DEFAULT, QUEUE_PRIORITY]:
            queue_key = self._get_queue_key(queue_name)
            stats['pending'][queue_name] = self.redis_client.zcard(queue_key)
        
        # Count scheduled jobs
        scheduled_key = self._get_queue_key(QUEUE_SCHEDULED)
        stats['scheduled'] = self.redis_client.zcard(scheduled_key)
        
        # Get global stats
        stats_key = self._get_stats_key()
        global_stats = self.redis_client.hgetall(stats_key)
        stats['processing'] = int(global_stats.get('jobs_processing', 0))
        stats['completed'] = int(global_stats.get('jobs_completed', 0))
        stats['failed'] = int(global_stats.get('jobs_failed', 0))
        stats['submitted'] = int(global_stats.get('jobs_submitted', 0))
        stats['retried'] = int(global_stats.get('jobs_retried', 0))
        
        return stats
    
    def _increment_stat(self, stat_name: str):
        """Increment a statistics counter."""
        stats_key = self._get_stats_key()
        self.redis_client.hincrby(stats_key, stat_name, 1)
    
    def get_jobs_by_status(self, status: str, limit: int = 100) -> List[Dict]:
        """Get jobs by status (requires scanning, use with caution)."""
        # This is a simplified version - in production, use Redis indexes
        jobs = []
        pattern = self._get_job_key('*')
        
        for key in self.redis_client.scan_iter(match=pattern):
            job_data = self.get_job(key.split(':')[1])
            if job_data and job_data.get('status') == status:
                jobs.append(job_data)
                if len(jobs) >= limit:
                    break
        
        return jobs

