"""
Browser Executor Module

Executes structured test plans using Playwright.
"""

from .browser_executor import BrowserExecutor, ExecutionResult, StepResult

__all__ = ["BrowserExecutor", "ExecutionResult", "StepResult"]
