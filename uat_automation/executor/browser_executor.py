"""
Browser Executor Module
Executes structured test plans using Playwright
"""
import asyncio
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright, Page, Browser, BrowserContext


@dataclass
class StepResult:
    """Result of a single test step"""
    step_number: int
    status: str  # PASSED, FAILED, SKIPPED
    duration_ms: int
    assertions_passed: int = 0
    assertions_failed: int = 0
    error_message: Optional[str] = None
    screenshot_path: Optional[str] = None
    retry_count: int = 0


@dataclass
class ExecutionResult:
    """Result of test plan execution"""
    run_id: str
    test_case_id: str
    overall_status: str  # PASSED, FAILED, ERROR
    duration_seconds: float
    steps_total: int
    steps_passed: int
    steps_failed: int
    steps_skipped: int
    step_results: List[StepResult] = field(default_factory=list)
    artifacts: Dict[str, List[str]] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class BrowserExecutor:
    """
    Executes structured test plans using Playwright
    """
    
    def __init__(
        self,
        evidence_dir: str,
        headless: bool = True,
        slow_mo: int = 0,
        timeout: int = 30000,
        capabilities: Dict = None,
        page_objects: Dict = None
    ):
        self.evidence_dir = Path(evidence_dir)
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.headless = headless
        self.slow_mo = slow_mo
        self.default_timeout = timeout
        
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
        self.capabilities = capabilities or {}
        self.page_objects = page_objects or {}
    
    async def setup(self, storage_state: str = None):
        """Initialize browser and context"""
        playwright = await async_playwright().start()
        
        self.browser = await playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo
        )
        
        context_options = {
            "viewport": {"width": 1920, "height": 1080},
            "record_video_dir": str(self.evidence_dir / "videos"),
            "record_video_size": {"width": 1920, "height": 1080}
        }
        
        if storage_state:
            context_options["storage_state"] = storage_state
        
        self.context = await self.browser.new_context(**context_options)
        
        # Enable tracing
        await self.context.tracing.start(
            screenshots=True,
            snapshots=True,
            sources=True
        )
        
        self.page = await self.context.new_page()
        self.page.set_default_timeout(self.default_timeout)
    
    async def teardown(self, run_id: str):
        """Clean up browser resources and save artifacts"""
        trace_path = None
        video_path = None
        
        try:
            # Stop tracing and save
            trace_path = self.evidence_dir / f"{run_id}_trace.zip"
            await self.context.tracing.stop(path=str(trace_path))
            
            # Get video path
            if self.page and self.page.video:
                video_path = await self.page.video.path()
        except Exception:
            pass
        
        # Close browser
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        
        return str(trace_path) if trace_path else None, str(video_path) if video_path else None
    
    async def execute(
        self,
        test_plan: Dict[str, Any],
        run_id: str,
        base_url: str
    ) -> ExecutionResult:
        """
        Execute a test plan and return results
        """
        start_time = datetime.utcnow()
        step_results = []
        artifacts = {"screenshots": [], "videos": [], "traces": []}
        
        test_case_id = test_plan.get("metadata", {}).get("source_test_id", "unknown")
        steps = test_plan.get("steps", [])
        
        try:
            await self.setup()
            
            # Navigate to base URL
            await self.page.goto(base_url)
            
            # Execute each step
            for step in steps:
                step_result = await self._execute_step(step, run_id)
                step_results.append(step_result)
                
                if step_result.screenshot_path:
                    artifacts["screenshots"].append(step_result.screenshot_path)
                
                # Stop on failure unless continue_on_failure is set
                if step_result.status == "FAILED" and not step.get("continue_on_failure", False):
                    break
            
            # Execute postcondition assertions
            postconditions = test_plan.get("postconditions", {})
            for assertion in postconditions.get("final_assertions", []):
                await self._execute_assertion(assertion)
            
            # Calculate results
            passed = sum(1 for r in step_results if r.status == "PASSED")
            failed = sum(1 for r in step_results if r.status == "FAILED")
            skipped = len(steps) - len(step_results)
            
            overall_status = "PASSED" if failed == 0 and skipped == 0 else "FAILED"
            
        except Exception as e:
            overall_status = "ERROR"
            passed = sum(1 for r in step_results if r.status == "PASSED")
            failed = sum(1 for r in step_results if r.status == "FAILED")
            skipped = len(steps) - len(step_results)
            
            # Capture error screenshot
            try:
                error_screenshot = await self._capture_screenshot(run_id, "error", "execution_error")
                artifacts["screenshots"].append(error_screenshot)
            except Exception:
                pass
        
        finally:
            trace_path, video_path = await self.teardown(run_id)
            if trace_path:
                artifacts["traces"].append(trace_path)
            if video_path:
                artifacts["videos"].append(video_path)
        
        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()
        
        return ExecutionResult(
            run_id=run_id,
            test_case_id=test_case_id,
            overall_status=overall_status,
            duration_seconds=duration,
            steps_total=len(steps),
            steps_passed=passed,
            steps_failed=failed,
            steps_skipped=skipped,
            step_results=step_results,
            artifacts=artifacts,
            metadata={
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "base_url": base_url,
                "ai_translation_hash": test_plan.get("metadata", {}).get("prompt_hash", "")
            }
        )
    
    async def _execute_step(self, step: Dict, run_id: str) -> StepResult:
        """Execute a single test step"""
        step_number = step.get("step_number", 0)
        action_type = step.get("action_type", "")
        start_time = datetime.utcnow()
        
        retry_count = 0
        max_retries = step.get("retry_count", 3)
        timeout = step.get("timeout_ms", self.default_timeout)
        
        while retry_count <= max_retries:
            try:
                # Execute the action
                if action_type == "capability":
                    await self._execute_capability(step)
                else:
                    await self._execute_action(step, timeout)
                
                # Execute assertions
                assertions_passed = 0
                assertions_failed = 0
                
                for assertion in step.get("assertions", []):
                    try:
                        await self._execute_assertion(assertion, timeout)
                        assertions_passed += 1
                    except AssertionError:
                        assertions_failed += 1
                
                # Capture screenshot if requested
                screenshot_path = None
                if step.get("screenshot", True):
                    screenshot_path = await self._capture_screenshot(
                        run_id, step_number, step.get("description", action_type)
                    )
                
                duration = int((datetime.utcnow() - start_time).total_seconds() * 1000)
                
                status = "PASSED" if assertions_failed == 0 else "FAILED"
                
                return StepResult(
                    step_number=step_number,
                    status=status,
                    duration_ms=duration,
                    assertions_passed=assertions_passed,
                    assertions_failed=assertions_failed,
                    screenshot_path=screenshot_path,
                    retry_count=retry_count
                )
                
            except Exception as e:
                retry_count += 1
                if retry_count > max_retries:
                    duration = int((datetime.utcnow() - start_time).total_seconds() * 1000)
                    screenshot_path = await self._capture_screenshot(
                        run_id, step_number, f"failure_{step.get('description', action_type)}"
                    )
                    
                    return StepResult(
                        step_number=step_number,
                        status="FAILED",
                        duration_ms=duration,
                        error_message=str(e),
                        screenshot_path=screenshot_path,
                        retry_count=retry_count - 1
                    )
                
                await asyncio.sleep(1)  # Wait before retry
        
        # Should not reach here, but return a failed result just in case
        return StepResult(
            step_number=step_number,
            status="FAILED",
            duration_ms=0,
            error_message="Max retries exceeded"
        )
    
    async def _execute_action(self, step: Dict, timeout: int):
        """Execute a browser action"""
        action_type = step.get("action_type", "")
        target = step.get("target", {})
        params = step.get("parameters", {})
        
        # Get selector with fallback
        selector = await self._get_selector(target)
        
        if action_type == "navigate":
            url = target.get("url_pattern", params.get("url", ""))
            await self.page.goto(url, timeout=timeout)
            
        elif action_type == "click":
            await self.page.click(selector, timeout=timeout)
            
        elif action_type == "type":
            text = params.get("text", params.get("value", ""))
            await self.page.fill(selector, text, timeout=timeout)
            
        elif action_type == "select":
            value = params.get("value", "")
            await self.page.select_option(selector, value, timeout=timeout)
            
        elif action_type == "hover":
            await self.page.hover(selector, timeout=timeout)
            
        elif action_type == "wait":
            wait_time = params.get("duration_ms", 1000)
            await asyncio.sleep(wait_time / 1000)
            
        elif action_type == "scroll":
            direction = params.get("direction", "down")
            distance = params.get("distance", 500)
            if direction == "down":
                await self.page.evaluate(f"window.scrollBy(0, {distance})")
            else:
                await self.page.evaluate(f"window.scrollBy(0, -{distance})")
                
        elif action_type == "upload":
            file_path = params.get("file_path", "")
            await self.page.set_input_files(selector, file_path, timeout=timeout)
            
        elif action_type == "verify":
            # Verification is handled by assertions
            pass
    
    async def _execute_capability(self, step: Dict):
        """Execute a capability from the capability library"""
        capability_name = step.get("capability_name")
        params = step.get("parameters", {})
        
        capability = self.capabilities.get(capability_name)
        if not capability:
            raise ValueError(f"Unknown capability: {capability_name}")
        
        for action in capability.get("actions", []):
            action_type = action.get("action")
            selector = action.get("selector", "")
            
            # Substitute parameters in selector
            for key, value in params.items():
                selector = selector.replace(f"{{{key}}}", str(value))
            
            if action_type == "navigate":
                await self.page.goto(action.get("url"))
            elif action_type == "click":
                await self.page.click(selector)
            elif action_type == "type":
                param_name = action.get("param")
                text = params.get(param_name, "")
                await self.page.fill(selector, text)
            elif action_type == "select":
                param_name = action.get("param")
                value = params.get(param_name, "")
                await self.page.select_option(selector, value)
            elif action_type == "wait":
                condition = action.get("condition")
                value = action.get("value", "")
                await self._wait_for_condition(condition, value, selector)
    
    async def _execute_assertion(self, assertion: Dict, timeout: int = None):
        """Execute an assertion"""
        timeout = timeout or self.default_timeout
        assertion_type = assertion.get("type", "")
        
        if assertion_type == "url_contains":
            await self.page.wait_for_url(f"**{assertion['value']}**", timeout=timeout)
            
        elif assertion_type == "url_equals":
            current_url = self.page.url
            assert current_url == assertion["value"], f"URL mismatch: {current_url} != {assertion['value']}"
            
        elif assertion_type == "element_visible":
            selector = await self._get_selector(assertion.get("selector", {}))
            await self.page.wait_for_selector(selector, state="visible", timeout=timeout)
            
        elif assertion_type == "element_hidden":
            selector = await self._get_selector(assertion.get("selector", {}))
            await self.page.wait_for_selector(selector, state="hidden", timeout=timeout)
            
        elif assertion_type == "element_text_contains":
            selector = await self._get_selector(assertion.get("selector", {}))
            element = await self.page.wait_for_selector(selector, timeout=timeout)
            text = await element.text_content()
            expected = assertion.get("expected_value", assertion.get("value", ""))
            assert expected in (text or ""), f"Text '{expected}' not found in '{text}'"
            
        elif assertion_type == "element_text_equals":
            selector = await self._get_selector(assertion.get("selector", {}))
            element = await self.page.wait_for_selector(selector, timeout=timeout)
            text = await element.text_content()
            expected = assertion.get("expected_value", assertion.get("value", ""))
            assert (text or "").strip() == expected.strip(), f"Text mismatch: '{text}' != '{expected}'"
            
        elif assertion_type == "element_value":
            selector = await self._get_selector(assertion.get("selector", {}))
            element = await self.page.wait_for_selector(selector, timeout=timeout)
            value = await element.input_value()
            expected = assertion.get("expected_value", "")
            assert value == expected, f"Value mismatch: '{value}' != '{expected}'"
            
        elif assertion_type == "element_count":
            selector = await self._get_selector(assertion.get("selector", {}))
            elements = await self.page.query_selector_all(selector)
            expected_count = int(assertion.get("value", 0))
            assert len(elements) == expected_count, f"Element count: {len(elements)} != {expected_count}"
            
        elif assertion_type == "page_title_contains":
            title = await self.page.title()
            expected = assertion.get("value", "")
            assert expected in title, f"Title '{expected}' not found in '{title}'"
    
    async def _get_selector(self, target: Dict) -> str:
        """Get selector from target with fallback support"""
        if not target:
            return ""
        
        strategy = target.get("selector_strategy", target.get("strategy", "css"))
        value = target.get("selector_value", target.get("value", ""))
        
        if strategy == "data-testid":
            return f"[data-testid='{value}']"
        elif strategy == "aria-label":
            return f"[aria-label='{value}']"
        elif strategy == "role":
            return f"[role='{value}']"
        elif strategy == "text":
            return f"text={value}"
        elif strategy == "xpath":
            return f"xpath={value}"
        elif strategy == "id":
            return f"#{value}"
        elif strategy == "name":
            return f"[name='{value}']"
        else:
            return value
    
    async def _wait_for_condition(self, condition: str, value: str, selector: str = None):
        """Wait for a specific condition"""
        if condition == "url_contains":
            await self.page.wait_for_url(f"**{value}**")
        elif condition == "element_visible":
            await self.page.wait_for_selector(selector or value, state="visible")
        elif condition == "element_hidden":
            await self.page.wait_for_selector(selector or value, state="hidden")
        elif condition == "network_idle":
            await self.page.wait_for_load_state("networkidle")
    
    async def _capture_screenshot(self, run_id: str, step: Any, description: str) -> str:
        """Capture and save a screenshot"""
        # Sanitize description for filename
        safe_description = "".join(c if c.isalnum() or c in "-_" else "_" for c in str(description))
        filename = f"{run_id}_step{step}_{safe_description}.png"
        filepath = self.evidence_dir / filename
        await self.page.screenshot(path=str(filepath), full_page=True)
        return str(filepath)
