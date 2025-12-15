"""
JIRA Reporter Module
Reports test execution results back to JIRA
"""
import json
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path

from ..connectors.jira_connector import JiraConnector, JiraConfig
from ..executor.browser_executor import ExecutionResult


class JiraReporter:
    """
    Reports test execution results to JIRA
    """
    
    def __init__(self, config: JiraConfig):
        self.connector = JiraConnector(config)
        self.config = config
    
    def report_execution(
        self,
        result: ExecutionResult,
        test_plan: Dict,
        evidence_urls: List[str] = None
    ) -> str:
        """
        Report test execution results to JIRA
        Returns the created execution issue key
        """
        # Map execution status to JIRA status
        status_mapping = {
            "PASSED": "Pass",
            "FAILED": "Fail",
            "ERROR": "Blocked"
        }
        
        jira_status = status_mapping.get(result.overall_status, "Blocked")
        
        # Build results dict for JIRA
        results_dict = {
            "run_id": result.run_id,
            "overall_status": result.overall_status,
            "duration_seconds": result.duration_seconds,
            "environment": result.metadata.get("base_url", "UAT"),
            "step_results": [
                {
                    "step_number": sr.step_number,
                    "status": sr.status,
                    "duration_ms": sr.duration_ms,
                    "error_message": sr.error_message
                }
                for sr in result.step_results
            ],
            "ai_translation_hash": test_plan.get("metadata", {}).get("prompt_hash", ""),
            "app_version": result.metadata.get("app_version", "unknown"),
            "metadata": result.metadata
        }
        
        # Create test execution in JIRA
        execution_key = self.connector.create_test_execution(
            test_case_key=result.test_case_id,
            status=jira_status,
            results=results_dict,
            evidence_links=evidence_urls or []
        )
        
        return execution_key
    
    def attach_evidence(
        self,
        issue_key: str,
        evidence_paths: List[str]
    ):
        """
        Attach evidence files to a JIRA issue
        """
        for path in evidence_paths:
            filepath = Path(path)
            if filepath.exists():
                self._upload_attachment(issue_key, filepath)
    
    def _upload_attachment(self, issue_key: str, filepath: Path):
        """Upload a single attachment to JIRA"""
        url = f"{self.connector.api_base}/issue/{issue_key}/attachments"
        
        # JIRA requires special header for attachments
        headers = {"X-Atlassian-Token": "no-check"}
        
        with open(filepath, "rb") as f:
            files = {"file": (filepath.name, f)}
            response = self.connector.session.post(
                url,
                headers=headers,
                files=files
            )
            response.raise_for_status()
    
    def add_execution_comment(
        self,
        issue_key: str,
        result: ExecutionResult,
        test_plan: Dict
    ):
        """
        Add a detailed comment to the test case with execution results
        """
        comment = self._build_execution_comment(result, test_plan)
        
        url = f"{self.connector.api_base}/issue/{issue_key}/comment"
        payload = {"body": comment}
        
        self.connector.session.post(url, json=payload)
    
    def _build_execution_comment(
        self,
        result: ExecutionResult,
        test_plan: Dict
    ) -> str:
        """Build formatted comment for JIRA"""
        status_icon = "(/) " if result.overall_status == "PASSED" else "(x) "
        
        step_table = self._build_step_table(result.step_results)
        
        return f"""
h2. {status_icon}Automated Test Execution

*Run ID*: {result.run_id}
*Status*: {result.overall_status}
*Duration*: {result.duration_seconds:.2f} seconds
*Executed*: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}

h3. Summary
||Metric||Value||
|Steps Total|{result.steps_total}|
|Steps Passed|{result.steps_passed}|
|Steps Failed|{result.steps_failed}|
|Steps Skipped|{result.steps_skipped}|

h3. Step Results
{step_table}

h3. Metadata
*AI Translation Hash*: {test_plan.get('metadata', {}).get('prompt_hash', 'N/A')[:16]}...
*Confidence Score*: {test_plan.get('metadata', {}).get('confidence_score', 'N/A')}

{{code:json}}
{json.dumps(result.metadata, indent=2)}
{{code}}
        """
    
    def _build_step_table(self, step_results: List) -> str:
        """Build JIRA table for step results"""
        if not step_results:
            return "No step results available"
        
        rows = ["||Step||Status||Duration||Error||"]
        for sr in step_results:
            status_icon = "(/) " if sr.status == "PASSED" else "(x) "
            error = sr.error_message[:50] + "..." if sr.error_message and len(sr.error_message) > 50 else (sr.error_message or "-")
            rows.append(f"|{sr.step_number}|{status_icon}{sr.status}|{sr.duration_ms}ms|{error}|")
        
        return "\n".join(rows)
    
    def update_test_case_status(
        self,
        test_case_key: str,
        status: str
    ):
        """
        Update the status of the test case based on execution result
        """
        self.connector.update_test_case_status(test_case_key, status)
