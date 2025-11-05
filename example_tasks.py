"""Example task functions for demonstration."""
import time
import random
from task_registry import task_registry


@task_registry.register('send_email')
def send_email(payload):
    """Example task: Send an email.
    
    Payload:
        {
            "to": "user@example.com",
            "subject": "Hello",
            "body": "This is a test email"
        }
    """
    print(f"Sending email to {payload.get('to')}...")
    time.sleep(random.uniform(0.5, 2.0))  # Simulate email sending
    return {'status': 'sent', 'to': payload.get('to')}


@task_registry.register('process_image')
def process_image(payload):
    """Example task: Process an image.
    
    Payload:
        {
            "image_url": "https://example.com/image.jpg",
            "operations": ["resize", "crop"]
        }
    """
    print(f"Processing image: {payload.get('image_url')}...")
    time.sleep(random.uniform(1.0, 3.0))  # Simulate image processing
    return {'status': 'processed', 'url': payload.get('image_url')}


@task_registry.register('generate_report')
def generate_report(payload):
    """Example task: Generate a report.
    
    Payload:
        {
            "report_type": "sales",
            "date_range": {"start": "2024-01-01", "end": "2024-01-31"}
        }
    """
    print(f"Generating {payload.get('report_type')} report...")
    time.sleep(random.uniform(2.0, 5.0))  # Simulate report generation
    return {
        'status': 'completed',
        'report_type': payload.get('report_type'),
        'generated_at': time.time()
    }


@task_registry.register('failing_task')
def failing_task(payload):
    """Example task that always fails (for testing retries)."""
    raise Exception("This task intentionally fails for testing retry logic")


@task_registry.register('slow_task')
def slow_task(payload):
    """Example task that takes a long time."""
    duration = payload.get('duration', 5)
    print(f"Running slow task for {duration} seconds...")
    time.sleep(duration)
    return {'status': 'completed', 'duration': duration}

