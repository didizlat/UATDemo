"""
Schemas Module

Provides JSON schemas for test plan validation.
"""

from .test_plan_schema import TEST_PLAN_SCHEMA, validate_test_plan

__all__ = ["TEST_PLAN_SCHEMA", "validate_test_plan"]
