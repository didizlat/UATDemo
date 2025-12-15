"""
Configuration Module

Provides configuration management for the UAT automation framework.
"""

from .settings import Settings, load_settings

__all__ = ["Settings", "load_settings"]
