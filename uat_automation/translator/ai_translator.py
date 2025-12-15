"""
AI Translator Module
Converts natural language test cases to structured test plans
"""
import hashlib
import json
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime

import jsonschema
from openai import OpenAI

from ..connectors.jira_connector import TestCase


@dataclass
class TranslationResult:
    """Result of AI translation"""
    success: bool
    test_plan: Optional[Dict[str, Any]]
    confidence_score: float
    requires_review: bool
    review_notes: List[str]
    prompt_hash: str
    response_hash: str
    error_message: Optional[str] = None


class AITranslator:
    """
    Translates natural language test cases into structured test plans
    """
    
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4-turbo",
        capability_library: Dict = None,
        page_objects: Dict = None,
        schema: Dict = None
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.capability_library = capability_library or {}
        self.page_objects = page_objects or {}
        self.schema = schema or {}
        self.version = "1.0.0"
    
    def translate(
        self,
        test_case: TestCase,
        environment: str = "uat",
        test_data_catalog: Dict = None
    ) -> TranslationResult:
        """
        Translate a test case into a structured test plan
        """
        # Build the translation prompt
        prompt = self._build_prompt(test_case, environment, test_data_catalog)
        prompt_hash = self._compute_hash(prompt)
        
        try:
            # Call the AI model
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,  # Low temperature for deterministic output
                response_format={"type": "json_object"}
            )
            
            response_text = response.choices[0].message.content
            response_hash = self._compute_hash(response_text)
            
            # Parse and validate the response
            test_plan = json.loads(response_text)
            
            # Add metadata
            test_plan["metadata"] = {
                "source_test_id": test_case.key,
                "translation_timestamp": datetime.utcnow().isoformat() + "Z",
                "translator_model": self.model,
                "translator_version": self.version,
                "prompt_hash": f"sha256:{prompt_hash}",
                "confidence_score": test_plan.get("metadata", {}).get("confidence_score", 0.8),
                "requires_human_review": test_plan.get("metadata", {}).get("requires_human_review", False),
                "review_notes": test_plan.get("metadata", {}).get("review_notes", [])
            }
            
            # Validate against schema
            validation_errors = self._validate_plan(test_plan)
            
            if validation_errors:
                return TranslationResult(
                    success=False,
                    test_plan=test_plan,
                    confidence_score=0.0,
                    requires_review=True,
                    review_notes=[f"Schema validation failed: {e}" for e in validation_errors],
                    prompt_hash=prompt_hash,
                    response_hash=response_hash,
                    error_message="Schema validation failed"
                )
            
            return TranslationResult(
                success=True,
                test_plan=test_plan,
                confidence_score=test_plan["metadata"]["confidence_score"],
                requires_review=test_plan["metadata"]["requires_human_review"],
                review_notes=test_plan["metadata"]["review_notes"],
                prompt_hash=prompt_hash,
                response_hash=response_hash
            )
            
        except json.JSONDecodeError as e:
            return TranslationResult(
                success=False,
                test_plan=None,
                confidence_score=0.0,
                requires_review=True,
                review_notes=["AI response was not valid JSON"],
                prompt_hash=prompt_hash,
                response_hash="",
                error_message=str(e)
            )
        except Exception as e:
            return TranslationResult(
                success=False,
                test_plan=None,
                confidence_score=0.0,
                requires_review=True,
                review_notes=[f"Translation failed: {str(e)}"],
                prompt_hash=prompt_hash,
                response_hash="",
                error_message=str(e)
            )
    
    def _get_system_prompt(self) -> str:
        """System prompt for the AI translator"""
        return """You are a test automation translator for a Financial Crimes Compliance (FCC) application.

Your task is to convert natural language test cases into structured, executable test plans following a strict JSON schema.

IMPORTANT RULES:
1. Use ONLY the capabilities and selectors from the provided UI capability library
2. If a step cannot be mapped to known capabilities, set requires_human_review to true and add a note
3. Be conservative with confidence scores - lower is better than overconfident
4. Prefer data-testid selectors when available, with fallbacks
5. Include appropriate assertions for each step
6. Set reasonable timeouts based on action complexity
7. Flag any ambiguous or unclear steps for human review

OUTPUT FORMAT:
Return a valid JSON object following the test plan schema. Include:
- metadata with confidence_score (0-1) and any review_notes
- preconditions with required role, environment, and test data
- steps array with detailed action specifications
- postconditions with cleanup and final assertions

Be precise and deterministic. The output must be executable by an automation framework."""
    
    def _build_prompt(
        self,
        test_case: TestCase,
        environment: str,
        test_data_catalog: Dict
    ) -> str:
        """Build the translation prompt with context"""
        return f"""
CONTEXT:
- Application: JSP-based Financial Crimes Compliance Tool
- Environment: {environment}
- Application URL: {self._get_env_url(environment)}

AVAILABLE CAPABILITIES:
{json.dumps(self.capability_library, indent=2)}

PAGE OBJECTS AND SELECTORS:
{json.dumps(self.page_objects, indent=2)}

TEST DATA CATALOG:
{json.dumps(test_data_catalog or {}, indent=2)}

TEST CASE TO TRANSLATE:
Issue Key: {test_case.key}
Summary: {test_case.summary}

Preconditions:
{test_case.preconditions}

Test Steps:
{self._format_test_steps(test_case.test_steps)}

Test Data:
{json.dumps(test_case.test_data, indent=2)}

Please translate this test case into a structured test plan following the schema.
"""
    
    def _format_test_steps(self, steps: List[Dict]) -> str:
        """Format test steps for the prompt"""
        formatted = []
        for i, step in enumerate(steps, 1):
            formatted.append(f"{i}. {step.get('action', '')}")
            if step.get('expected'):
                formatted.append(f"   Expected: {step['expected']}")
        return "\n".join(formatted)
    
    def _get_env_url(self, environment: str) -> str:
        """Get application URL for environment"""
        urls = {
            "uat": "https://uat.fcc-tool.internal",
            "qa": "https://qa.fcc-tool.internal",
            "staging": "https://staging.fcc-tool.internal",
            "dev": "https://dev.fcc-tool.internal"
        }
        return urls.get(environment, urls["uat"])
    
    def _validate_plan(self, test_plan: Dict) -> List[str]:
        """Validate test plan against schema"""
        errors = []
        if self.schema:
            try:
                jsonschema.validate(test_plan, self.schema)
            except jsonschema.ValidationError as e:
                errors.append(str(e.message))
            except jsonschema.SchemaError as e:
                errors.append(f"Schema error: {str(e)}")
        return errors
    
    def _compute_hash(self, content: str) -> str:
        """Compute SHA-256 hash of content"""
        return hashlib.sha256(content.encode()).hexdigest()
