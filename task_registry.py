"""Task registry for registering and executing Python functions."""
from typing import Dict, Callable, Any
import importlib
import inspect


class TaskRegistry:
    """Registry for task functions."""
    
    def __init__(self):
        self.tasks: Dict[str, Callable] = {}
    
    def register(self, name: str = None):
        """Decorator to register a task function."""
        def decorator(func: Callable):
            task_name = name or func.__name__
            self.tasks[task_name] = func
            return func
        return decorator
    
    def register_function(self, func: Callable, name: str = None):
        """Register a function as a task."""
        task_name = name or func.__name__
        self.tasks[task_name] = func
    
    def execute_task(self, task_name: str, payload: Dict) -> Any:
        """Execute a registered task.
        
        Args:
            task_name: Name of the task to execute
            payload: Payload for the task
            
        Returns:
            Task result
            
        Raises:
            ValueError: If task is not registered
        """
        if task_name not in self.tasks:
            raise ValueError(f"Task '{task_name}' is not registered")
        
        func = self.tasks[task_name]
        
        # Check if function accepts keyword arguments
        sig = inspect.signature(func)
        params = list(sig.parameters.keys())
        
        if len(params) == 0:
            return func()
        elif len(params) == 1:
            # Pass payload as single argument
            return func(payload)
        else:
            # Unpack payload as keyword arguments
            return func(**payload)
    
    def get_task_names(self) -> list:
        """Get list of registered task names."""
        return list(self.tasks.keys())
    
    def load_tasks_from_module(self, module_path: str):
        """Load tasks from a Python module."""
        module = importlib.import_module(module_path)
        for name in dir(module):
            obj = getattr(module, name)
            if callable(obj) and hasattr(obj, '__task_registered__'):
                self.register_function(obj, name)


# Global task registry instance
task_registry = TaskRegistry()

