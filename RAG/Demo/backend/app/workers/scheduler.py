"""Scheduler for running periodic tasks."""

import asyncio
from typing import Dict, Any, Callable, List
from datetime import datetime, timedelta


class Task:
    """Represents a scheduled task."""
    
    def __init__(self, name: str, func: Callable, interval: int):
        self.name = name
        self.func = func
        self.interval = interval  # in seconds
        self.last_run = None
        self.enabled = True


class Scheduler:
    """Scheduler for running periodic tasks."""
    
    def __init__(self):
        self.tasks: List[Task] = []
        self.running = False
    
    def add_task(self, name: str, func: Callable, interval: int):
        """Add a task to the scheduler."""
        task = Task(name, func, interval)
        self.tasks.append(task)
    
    async def start(self):
        """Start the scheduler."""
        self.running = True
        
        while self.running:
            now = datetime.utcnow()
            
            for task in self.tasks:
                if not task.enabled:
                    continue
                
                # Check if it's time to run the task
                if task.last_run is None or (now - task.last_run).total_seconds() >= task.interval:
                    try:
                        await task.func()
                        task.last_run = now
                    except Exception as e:
                        print(f"Error running task {task.name}: {e}")
            
            await asyncio.sleep(1)  # Check every second
    
    def stop(self):
        """Stop the scheduler."""
        self.running = False
    
    def enable_task(self, name: str):
        """Enable a task."""
        for task in self.tasks:
            if task.name == name:
                task.enabled = True
                break
    
    def disable_task(self, name: str):
        """Disable a task."""
        for task in self.tasks:
            if task.name == name:
                task.enabled = False
                break


# Global scheduler instance
scheduler = Scheduler()