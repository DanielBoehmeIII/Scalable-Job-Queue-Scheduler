"""Worker process for pulling and executing jobs."""
import time
import signal
import sys
import traceback
from typing import Optional
from queue_manager import QueueManager
from task_registry import task_registry
from config import (
    WORKER_CONCURRENCY, WORKER_TIMEOUT, MAX_RETRIES,
    RETRY_DELAY_BASE, RETRY_DELAY_MAX, QUEUE_DEFAULT
)


class Worker:
    """Worker that pulls jobs from queue and executes them."""
    
    def __init__(self, queue: str = QUEUE_DEFAULT, concurrency: int = None):
        self.queue_manager = QueueManager()
        self.queue = queue
        self.concurrency = concurrency or WORKER_CONCURRENCY
        self.running = False
        self.processed_count = 0
        self.failed_count = 0
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        print(f"\nReceived signal {signum}, shutting down gracefully...")
        self.running = False
    
    def _calculate_retry_delay(self, retry_count: int) -> float:
        """Calculate exponential backoff delay for retries.
        
        Args:
            retry_count: Current retry attempt number
            
        Returns:
            Delay in seconds
        """
        delay = RETRY_DELAY_BASE * (2 ** retry_count)
        return min(delay, RETRY_DELAY_MAX)
    
    def _execute_job(self, job_data: dict) -> tuple:
        """Execute a single job.
        
        Returns:
            Tuple of (success: bool, result: Any, error: str)
        """
        job_id = job_data['id']
        task_name = job_data['task_name']
        payload = job_data.get('payload', {})
        
        try:
            print(f"[Worker] Executing job {job_id}: {task_name}")
            start_time = time.time()
            
            # Execute the task
            result = task_registry.execute_task(task_name, payload)
            
            execution_time = time.time() - start_time
            print(f"[Worker] Job {job_id} completed in {execution_time:.2f}s")
            
            return True, result, None
            
        except Exception as e:
            error_msg = str(e)
            error_traceback = traceback.format_exc()
            print(f"[Worker] Job {job_id} failed: {error_msg}")
            print(f"[Worker] Traceback: {error_traceback}")
            
            return False, None, error_msg
    
    def _process_job(self, job_data: dict):
        """Process a job with retry logic."""
        job_id = job_data['id']
        max_retries = job_data.get('max_retries', MAX_RETRIES)
        retry_count = job_data.get('retry_count', 0)
        
        success, result, error = self._execute_job(job_data)
        
        if success:
            # Job completed successfully
            self.queue_manager.update_job_status(
                job_id,
                'completed',
                result={'result': result}
            )
            self.processed_count += 1
        else:
            # Job failed - check if we should retry
            if retry_count < max_retries:
                # Calculate exponential backoff delay
                delay = self._calculate_retry_delay(retry_count)
                print(f"[Worker] Retrying job {job_id} in {delay}s (attempt {retry_count + 1}/{max_retries})")
                
                # Update job status to pending and re-queue with delay
                self.queue_manager.retry_job(job_id, delay=delay)
            else:
                # Max retries exceeded - mark as failed
                print(f"[Worker] Job {job_id} failed after {max_retries} retries")
                self.queue_manager.update_job_status(
                    job_id,
                    'failed',
                    error=error
                )
                self.failed_count += 1
    
    def run(self):
        """Main worker loop."""
        print(f"[Worker] Starting worker for queue '{self.queue}'")
        print(f"[Worker] Concurrency: {self.concurrency}")
        self.running = True
        
        while self.running:
            try:
                # Pull a job from the queue
                job_data = self.queue_manager.pull_job(self.queue)
                
                if job_data:
                    self._process_job(job_data)
                else:
                    # No jobs available, wait a bit
                    time.sleep(0.5)
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"[Worker] Error in worker loop: {e}")
                traceback.print_exc()
                time.sleep(1)
        
        print(f"\n[Worker] Shutting down...")
        print(f"[Worker] Processed: {self.processed_count}, Failed: {self.failed_count}")


def main():
    """Main entry point for worker."""
    import argparse
    
    # Optionally import example tasks for testing
    try:
        import example_tasks
        print("[Worker] Example tasks loaded")
    except ImportError:
        pass  # No example tasks, user will register their own
    
    parser = argparse.ArgumentParser(description='Job Queue Worker')
    parser.add_argument('--queue', default=QUEUE_DEFAULT, help='Queue name to process')
    parser.add_argument('--concurrency', type=int, default=WORKER_CONCURRENCY,
                       help='Number of concurrent workers')
    args = parser.parse_args()
    
    worker = Worker(queue=args.queue, concurrency=args.concurrency)
    worker.run()


if __name__ == '__main__':
    main()

