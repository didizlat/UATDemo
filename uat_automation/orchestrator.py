"""
Test Orchestrator Module
Coordinates the end-to-end test execution pipeline
"""
import asyncio
import json
import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

import structlog

from .connectors.jira_connector import JiraConnector, JiraConfig, TestCase
from .translator.ai_translator import AITranslator, TranslationResult
from .executor.browser_executor import BrowserExecutor, ExecutionResult
from .evidence.pii_redactor import PIIRedactor
from .reporter.jira_reporter import JiraReporter
from .schemas.test_plan_schema import validate_test_plan
from .config.settings import Settings


logger = structlog.get_logger()


class TestOrchestrator:
    """
    Orchestrates the complete UAT automation pipeline:
    1. Fetch test cases from JIRA
    2. Translate to structured test plans using AI
    3. Execute tests using Playwright
    4. Collect and redact evidence
    5. Report results back to JIRA
    """
    
    def __init__(self, settings: Settings):
        self.settings = settings
        
        # Initialize JIRA connector
        jira_config = JiraConfig(
            base_url=settings.jira.base_url,
            username=settings.jira.username,
            api_token=settings.jira.api_token,
            project_key=settings.jira.project_key,
            is_cloud=settings.jira.is_cloud
        )
        self.jira_connector = JiraConnector(jira_config)
        self.jira_reporter = JiraReporter(jira_config)
        
        # Load capability library and page objects
        self.capability_library = self._load_json(settings.capability_library_path)
        self.selector_registry = self._load_json(settings.selector_registry_path)
        
        # Initialize AI translator
        self.translator = AITranslator(
            api_key=settings.openai.api_key,
            model=settings.openai.model,
            capability_library=self.capability_library,
            page_objects=self.selector_registry
        )
        
        # Initialize browser executor
        self.executor = BrowserExecutor(
            evidence_dir=settings.evidence.evidence_dir,
            headless=settings.browser.headless,
            slow_mo=settings.browser.slow_mo,
            timeout=settings.browser.default_timeout,
            capabilities=self.capability_library,
            page_objects=self.selector_registry
        )
        
        # Initialize PII redactor
        self.redactor = PIIRedactor()
        
        # Ensure directories exist
        Path(settings.evidence.evidence_dir).mkdir(parents=True, exist_ok=True)
        Path(settings.evidence.log_dir).mkdir(parents=True, exist_ok=True)
    
    def _load_json(self, path: str) -> Dict:
        """Load JSON file if path exists"""
        if path and Path(path).exists():
            with open(path, "r") as f:
                return json.load(f)
        return {}
    
    async def run_test_case(
        self,
        test_case_key: str,
        skip_review: bool = False
    ) -> Dict[str, Any]:
        """
        Run a single test case through the complete pipeline
        """
        run_id = f"{test_case_key}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        logger.info("Starting test execution", run_id=run_id, test_case=test_case_key)
        
        result = {
            "run_id": run_id,
            "test_case_key": test_case_key,
            "status": "PENDING",
            "translation": None,
            "execution": None,
            "jira_execution_key": None,
            "errors": []
        }
        
        try:
            # Step 1: Fetch test case from JIRA
            logger.info("Fetching test case from JIRA", test_case=test_case_key)
            test_case = self.jira_connector.get_test_case(test_case_key)
            
            # Step 2: Translate to structured test plan
            logger.info("Translating test case", test_case=test_case_key)
            translation = self.translator.translate(
                test_case=test_case,
                environment=self.settings.environment
            )
            result["translation"] = {
                "success": translation.success,
                "confidence_score": translation.confidence_score,
                "requires_review": translation.requires_review,
                "review_notes": translation.review_notes
            }
            
            if not translation.success:
                result["status"] = "TRANSLATION_FAILED"
                result["errors"].append(translation.error_message)
                return result
            
            # Step 3: Check if human review is required
            if translation.requires_review and not skip_review:
                result["status"] = "PENDING_REVIEW"
                logger.info("Test plan requires human review", test_case=test_case_key)
                return result
            
            # Step 4: Validate test plan
            validation_errors = validate_test_plan(translation.test_plan)
            if validation_errors:
                result["status"] = "VALIDATION_FAILED"
                result["errors"].extend(validation_errors)
                return result
            
            # Step 5: Execute test plan
            logger.info("Executing test plan", test_case=test_case_key)
            execution = await self.executor.execute(
                test_plan=translation.test_plan,
                run_id=run_id,
                base_url=self.settings.base_url
            )
            
            result["execution"] = {
                "overall_status": execution.overall_status,
                "duration_seconds": execution.duration_seconds,
                "steps_total": execution.steps_total,
                "steps_passed": execution.steps_passed,
                "steps_failed": execution.steps_failed,
                "steps_skipped": execution.steps_skipped
            }
            
            # Step 6: Redact PII from evidence
            if self.settings.evidence.redact_pii:
                logger.info("Redacting PII from evidence", run_id=run_id)
                await self._redact_evidence(execution.artifacts.get("screenshots", []))
            
            # Step 7: Report results to JIRA
            logger.info("Reporting results to JIRA", test_case=test_case_key)
            execution_key = self.jira_reporter.report_execution(
                result=execution,
                test_plan=translation.test_plan,
                evidence_urls=execution.artifacts.get("screenshots", [])
            )
            result["jira_execution_key"] = execution_key
            
            # Step 8: Attach evidence to JIRA
            all_evidence = (
                execution.artifacts.get("screenshots", []) +
                execution.artifacts.get("videos", []) +
                execution.artifacts.get("traces", [])
            )
            self.jira_reporter.attach_evidence(execution_key, all_evidence)
            
            result["status"] = execution.overall_status
            logger.info(
                "Test execution completed",
                run_id=run_id,
                status=execution.overall_status,
                execution_key=execution_key
            )
            
        except Exception as e:
            result["status"] = "ERROR"
            result["errors"].append(str(e))
            logger.error("Test execution failed", run_id=run_id, error=str(e))
        
        return result
    
    async def run_test_suite(
        self,
        jql: str = None,
        test_case_keys: List[str] = None,
        skip_review: bool = False,
        parallel: bool = False,
        max_parallel: int = 3
    ) -> Dict[str, Any]:
        """
        Run multiple test cases
        """
        suite_id = f"suite_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        logger.info("Starting test suite", suite_id=suite_id)
        
        # Get test cases
        if test_case_keys:
            test_cases = [self.jira_connector.get_test_case(key) for key in test_case_keys]
        elif jql:
            test_cases = self.jira_connector.search_test_cases(jql=jql)
        else:
            test_cases = self.jira_connector.search_test_cases()
        
        logger.info(f"Found {len(test_cases)} test cases to execute")
        
        results = {
            "suite_id": suite_id,
            "total": len(test_cases),
            "passed": 0,
            "failed": 0,
            "errors": 0,
            "pending_review": 0,
            "test_results": []
        }
        
        if parallel:
            # Run tests in parallel with semaphore
            semaphore = asyncio.Semaphore(max_parallel)
            
            async def run_with_semaphore(tc):
                async with semaphore:
                    return await self.run_test_case(tc.key, skip_review)
            
            tasks = [run_with_semaphore(tc) for tc in test_cases]
            test_results = await asyncio.gather(*tasks, return_exceptions=True)
        else:
            # Run tests sequentially
            test_results = []
            for tc in test_cases:
                result = await self.run_test_case(tc.key, skip_review)
                test_results.append(result)
        
        # Aggregate results
        for result in test_results:
            if isinstance(result, Exception):
                results["errors"] += 1
                results["test_results"].append({
                    "status": "ERROR",
                    "error": str(result)
                })
            else:
                results["test_results"].append(result)
                if result["status"] == "PASSED":
                    results["passed"] += 1
                elif result["status"] == "FAILED":
                    results["failed"] += 1
                elif result["status"] == "PENDING_REVIEW":
                    results["pending_review"] += 1
                else:
                    results["errors"] += 1
        
        logger.info(
            "Test suite completed",
            suite_id=suite_id,
            passed=results["passed"],
            failed=results["failed"],
            errors=results["errors"]
        )
        
        return results
    
    async def _redact_evidence(self, screenshot_paths: List[str]):
        """Redact PII from screenshots"""
        for path in screenshot_paths:
            if Path(path).exists():
                self.redactor.redact_image(
                    image_path=path,
                    output_path=path,  # Overwrite original
                    use_ocr=self.settings.evidence.use_ocr
                )
