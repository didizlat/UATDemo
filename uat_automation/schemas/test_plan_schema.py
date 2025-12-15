"""
Test Plan Schema
JSON Schema for validating AI-generated test plans
"""
from typing import Dict, List, Any
import jsonschema


TEST_PLAN_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "UAT Test Plan",
    "description": "Schema for AI-translated test plans",
    "type": "object",
    "required": ["metadata", "preconditions", "steps", "postconditions"],
    "properties": {
        "metadata": {
            "type": "object",
            "required": ["source_test_id", "translation_timestamp", "translator_version"],
            "properties": {
                "source_test_id": {
                    "type": "string",
                    "description": "JIRA issue key of the source test case"
                },
                "translation_timestamp": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 timestamp of translation"
                },
                "translator_model": {
                    "type": "string",
                    "description": "AI model used for translation"
                },
                "translator_version": {
                    "type": "string",
                    "description": "Version of the translator"
                },
                "prompt_hash": {
                    "type": "string",
                    "description": "SHA-256 hash of the prompt for reproducibility"
                },
                "confidence_score": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "AI confidence in the translation (0-1)"
                },
                "requires_human_review": {
                    "type": "boolean",
                    "description": "Whether human review is required before execution"
                },
                "review_notes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notes for human reviewer"
                }
            }
        },
        "preconditions": {
            "type": "object",
            "required": ["environment"],
            "properties": {
                "required_role": {
                    "type": "string",
                    "description": "User role required for test execution"
                },
                "environment": {
                    "type": "string",
                    "enum": ["dev", "qa", "uat", "staging", "prod"],
                    "description": "Target environment"
                },
                "test_data": {
                    "type": "object",
                    "description": "Test data requirements"
                },
                "setup_steps": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/step"},
                    "description": "Steps to execute before main test"
                }
            }
        },
        "steps": {
            "type": "array",
            "minItems": 1,
            "items": {"$ref": "#/definitions/step"},
            "description": "Main test steps"
        },
        "postconditions": {
            "type": "object",
            "properties": {
                "cleanup_steps": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/step"},
                    "description": "Cleanup steps after test"
                },
                "final_assertions": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/assertion"},
                    "description": "Final assertions to verify test success"
                }
            }
        }
    },
    "definitions": {
        "step": {
            "type": "object",
            "required": ["step_number", "description", "action_type"],
            "properties": {
                "step_number": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Sequential step number"
                },
                "description": {
                    "type": "string",
                    "description": "Human-readable description of the step"
                },
                "action_type": {
                    "type": "string",
                    "enum": [
                        "navigate", "click", "type", "select", "hover",
                        "wait", "scroll", "upload", "verify", "capability"
                    ],
                    "description": "Type of action to perform"
                },
                "capability_name": {
                    "type": "string",
                    "description": "Name of capability from UI capability library"
                },
                "target": {
                    "$ref": "#/definitions/target",
                    "description": "Target element for the action"
                },
                "parameters": {
                    "type": "object",
                    "description": "Action-specific parameters"
                },
                "assertions": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/assertion"},
                    "description": "Assertions to verify after step"
                },
                "timeout_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 30000,
                    "description": "Timeout in milliseconds"
                },
                "retry_count": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 3,
                    "description": "Number of retries on failure"
                },
                "continue_on_failure": {
                    "type": "boolean",
                    "default": False,
                    "description": "Whether to continue test on step failure"
                },
                "screenshot": {
                    "type": "boolean",
                    "default": True,
                    "description": "Whether to capture screenshot after step"
                }
            }
        },
        "target": {
            "type": "object",
            "properties": {
                "selector_strategy": {
                    "type": "string",
                    "enum": [
                        "data-testid", "aria-label", "role", "text",
                        "xpath", "css", "id", "name"
                    ],
                    "description": "Strategy for locating element"
                },
                "selector_value": {
                    "type": "string",
                    "description": "Selector value"
                },
                "fallback_selectors": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "strategy": {"type": "string"},
                            "value": {"type": "string"}
                        }
                    },
                    "description": "Fallback selectors if primary fails"
                },
                "url_pattern": {
                    "type": "string",
                    "description": "URL pattern for navigation actions"
                }
            }
        },
        "assertion": {
            "type": "object",
            "required": ["type"],
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "url_contains", "url_equals",
                        "element_visible", "element_hidden",
                        "element_text_contains", "element_text_equals",
                        "element_value", "element_count",
                        "page_title_contains"
                    ],
                    "description": "Type of assertion"
                },
                "selector": {
                    "$ref": "#/definitions/target",
                    "description": "Target element for assertion"
                },
                "expected_value": {
                    "type": "string",
                    "description": "Expected value for assertion"
                },
                "value": {
                    "type": ["string", "integer"],
                    "description": "Value for assertion (alternative to expected_value)"
                },
                "timeout_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 10000,
                    "description": "Timeout for assertion"
                }
            }
        }
    }
}


def validate_test_plan(test_plan: Dict[str, Any]) -> List[str]:
    """
    Validate a test plan against the schema
    Returns list of validation errors (empty if valid)
    """
    errors = []
    try:
        jsonschema.validate(test_plan, TEST_PLAN_SCHEMA)
    except jsonschema.ValidationError as e:
        errors.append(f"Validation error at {e.json_path}: {e.message}")
    except jsonschema.SchemaError as e:
        errors.append(f"Schema error: {e.message}")
    
    return errors
