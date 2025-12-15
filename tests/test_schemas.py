"""
Tests for test plan schema validation
"""
import pytest
from uat_automation.schemas.test_plan_schema import TEST_PLAN_SCHEMA, validate_test_plan


class TestSchemaValidation:
    """Tests for schema validation"""
    
    def test_valid_test_plan(self):
        """Test that a valid test plan passes validation"""
        valid_plan = {
            "metadata": {
                "source_test_id": "FCC-123",
                "translation_timestamp": "2024-01-15T10:30:00Z",
                "translator_version": "1.0.0",
                "translator_model": "gpt-4-turbo",
                "confidence_score": 0.95,
                "requires_human_review": False,
                "review_notes": []
            },
            "preconditions": {
                "environment": "uat",
                "required_role": "analyst",
                "test_data": {"customer_id": "CUST001"}
            },
            "steps": [
                {
                    "step_number": 1,
                    "description": "Navigate to login page",
                    "action_type": "navigate",
                    "target": {
                        "url_pattern": "/login"
                    },
                    "assertions": [
                        {
                            "type": "url_contains",
                            "value": "/login"
                        }
                    ]
                },
                {
                    "step_number": 2,
                    "description": "Enter username",
                    "action_type": "type",
                    "target": {
                        "selector_strategy": "data-testid",
                        "selector_value": "username-input"
                    },
                    "parameters": {
                        "text": "testuser"
                    }
                }
            ],
            "postconditions": {
                "cleanup_steps": [],
                "final_assertions": [
                    {
                        "type": "url_contains",
                        "value": "/dashboard"
                    }
                ]
            }
        }
        
        errors = validate_test_plan(valid_plan)
        assert len(errors) == 0
    
    def test_missing_required_fields(self):
        """Test that missing required fields are caught"""
        invalid_plan = {
            "metadata": {
                "source_test_id": "FCC-123"
                # Missing translation_timestamp and translator_version
            },
            "preconditions": {
                "environment": "uat"
            },
            "steps": [],
            "postconditions": {}
        }
        
        errors = validate_test_plan(invalid_plan)
        assert len(errors) > 0
    
    def test_invalid_action_type(self):
        """Test that invalid action types are caught"""
        invalid_plan = {
            "metadata": {
                "source_test_id": "FCC-123",
                "translation_timestamp": "2024-01-15T10:30:00Z",
                "translator_version": "1.0.0"
            },
            "preconditions": {
                "environment": "uat"
            },
            "steps": [
                {
                    "step_number": 1,
                    "description": "Invalid action",
                    "action_type": "invalid_action"  # Invalid action type
                }
            ],
            "postconditions": {}
        }
        
        errors = validate_test_plan(invalid_plan)
        assert len(errors) > 0
    
    def test_invalid_environment(self):
        """Test that invalid environment values are caught"""
        invalid_plan = {
            "metadata": {
                "source_test_id": "FCC-123",
                "translation_timestamp": "2024-01-15T10:30:00Z",
                "translator_version": "1.0.0"
            },
            "preconditions": {
                "environment": "invalid_env"  # Invalid environment
            },
            "steps": [
                {
                    "step_number": 1,
                    "description": "Test step",
                    "action_type": "click"
                }
            ],
            "postconditions": {}
        }
        
        errors = validate_test_plan(invalid_plan)
        assert len(errors) > 0
    
    def test_empty_steps(self):
        """Test that empty steps array is caught"""
        invalid_plan = {
            "metadata": {
                "source_test_id": "FCC-123",
                "translation_timestamp": "2024-01-15T10:30:00Z",
                "translator_version": "1.0.0"
            },
            "preconditions": {
                "environment": "uat"
            },
            "steps": [],  # Empty steps
            "postconditions": {}
        }
        
        errors = validate_test_plan(invalid_plan)
        assert len(errors) > 0
