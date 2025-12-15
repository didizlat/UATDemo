"""
JIRA Connector Module
Handles authentication and communication with JIRA REST API
"""
import json
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime

import requests
from requests.auth import HTTPBasicAuth


@dataclass
class JiraConfig:
    """Configuration for JIRA connection"""
    base_url: str  # e.g., "https://your-domain.atlassian.net" or "https://jira.internal.com"
    username: str  # Email for Cloud, username for Data Center
    api_token: str  # API token or PAT
    project_key: str
    is_cloud: bool = True


@dataclass
class TestCase:
    """Represents a test case from JIRA"""
    key: str
    summary: str
    description: str
    preconditions: str
    test_steps: List[Dict[str, str]]
    expected_results: List[str]
    test_data: Dict[str, Any]
    environment: str
    priority: str
    labels: List[str]
    attachments: List[str]
    created: datetime
    updated: datetime


class JiraConnector:
    """
    Connector for JIRA REST API operations
    Supports both JIRA Cloud and Data Center
    """
    
    def __init__(self, config: JiraConfig):
        self.config = config
        self.session = requests.Session()
        self.session.auth = HTTPBasicAuth(config.username, config.api_token)
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json"
        })
        
        # API version differs between Cloud and Data Center
        self.api_base = f"{config.base_url}/rest/api/{'3' if config.is_cloud else '2'}"
    
    def get_test_case(self, issue_key: str) -> TestCase:
        """
        Fetch a single test case by issue key
        """
        url = f"{self.api_base}/issue/{issue_key}"
        params = {"expand": "renderedFields"}
        
        response = self.session.get(url, params=params)
        response.raise_for_status()
        
        data = response.json()
        return self._parse_test_case(data)
    
    def search_test_cases(
        self, 
        jql: str = None, 
        max_results: int = 100,
        start_at: int = 0
    ) -> List[TestCase]:
        """
        Search for test cases using JQL
        
        Example JQL:
        - project = FCC AND issuetype = "Test Case" AND status = "Ready for Automation"
        - project = FCC AND labels = "regression" AND updated >= -7d
        """
        if jql is None:
            jql = f'project = {self.config.project_key} AND issuetype = "Test Case"'
        
        url = f"{self.api_base}/search"
        payload = {
            "jql": jql,
            "maxResults": max_results,
            "startAt": start_at,
            "expand": ["renderedFields"],
            "fields": [
                "summary", "description", "priority", "labels",
                "created", "updated", "attachment",
                "customfield_10100",  # Preconditions (example)
                "customfield_10101",  # Test Steps (example)
                "customfield_10102",  # Expected Results (example)
                "customfield_10103",  # Test Data (example)
                "customfield_10104",  # Environment (example)
            ]
        }
        
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        return [self._parse_test_case(issue) for issue in data.get("issues", [])]
    
    def _parse_test_case(self, data: Dict) -> TestCase:
        """
        Parse JIRA issue data into TestCase object
        Customize field mappings based on your JIRA configuration
        """
        fields = data.get("fields", {})
        
        # Parse test steps from custom field or description
        test_steps = self._parse_test_steps(
            fields.get("customfield_10101") or fields.get("description", "")
        )
        
        # Handle datetime parsing safely
        created_str = fields.get("created", "")
        updated_str = fields.get("updated", "")
        
        try:
            created = datetime.fromisoformat(created_str.replace("Z", "+00:00")) if created_str else datetime.now()
        except (ValueError, AttributeError):
            created = datetime.now()
            
        try:
            updated = datetime.fromisoformat(updated_str.replace("Z", "+00:00")) if updated_str else datetime.now()
        except (ValueError, AttributeError):
            updated = datetime.now()
        
        return TestCase(
            key=data.get("key", ""),
            summary=fields.get("summary", ""),
            description=fields.get("description", ""),
            preconditions=fields.get("customfield_10100", "") or "",
            test_steps=test_steps,
            expected_results=self._parse_expected_results(fields.get("customfield_10102", "")),
            test_data=self._parse_test_data(fields.get("customfield_10103", "")),
            environment=fields.get("customfield_10104", "UAT") or "UAT",
            priority=fields.get("priority", {}).get("name", "Medium") if fields.get("priority") else "Medium",
            labels=fields.get("labels", []),
            attachments=[att.get("filename") for att in fields.get("attachment", [])],
            created=created,
            updated=updated
        )
    
    def _parse_test_steps(self, content: str) -> List[Dict[str, str]]:
        """
        Parse test steps from structured text
        Expected format:
        1. [Action]: Description
           Expected: Expected result
        """
        if not content:
            return []
            
        steps = []
        lines = content.split("\n")
        current_step = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check for step number pattern
            if line and line[0].isdigit() and "." in line[:3]:
                if current_step:
                    steps.append(current_step)
                current_step = {
                    "action": line.split(".", 1)[1].strip() if "." in line else line,
                    "expected": ""
                }
            elif line.lower().startswith("expected:") and current_step:
                current_step["expected"] = line.split(":", 1)[1].strip()
        
        if current_step:
            steps.append(current_step)
        
        return steps
    
    def _parse_expected_results(self, content: str) -> List[str]:
        """Parse expected results from custom field"""
        if not content:
            return []
        return [r.strip() for r in content.split("\n") if r.strip()]
    
    def _parse_test_data(self, content: str) -> Dict[str, Any]:
        """Parse test data from custom field (JSON or key-value format)"""
        if not content:
            return {}
        
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # Parse key-value format
            data = {}
            for line in content.split("\n"):
                if ":" in line:
                    key, value = line.split(":", 1)
                    data[key.strip()] = value.strip()
            return data
    
    def create_test_execution(
        self,
        test_case_key: str,
        status: str,
        results: Dict[str, Any],
        evidence_links: List[str]
    ) -> str:
        """
        Create a test execution record linked to the test case
        Returns the created issue key
        """
        url = f"{self.api_base}/issue"
        
        # Build execution summary
        execution_summary = self._build_execution_summary(results)
        
        payload = {
            "fields": {
                "project": {"key": self.config.project_key},
                "issuetype": {"name": "Test Execution"},
                "summary": f"Execution: {test_case_key} - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                "description": execution_summary,
                "customfield_10200": {"key": test_case_key},  # Link to test case
                "customfield_10201": status,  # Execution status
                "labels": ["automated", "uat"]
            }
        }
        
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        
        execution_key = response.json().get("key")
        
        # Add comment with detailed results
        self._add_execution_comment(execution_key, results, evidence_links)
        
        return execution_key
    
    def _build_execution_summary(self, results: Dict[str, Any]) -> str:
        """Build formatted execution summary"""
        return f"""
h2. Test Execution Summary

*Status*: {results.get('overall_status', 'UNKNOWN')}
*Duration*: {results.get('duration_seconds', 0)} seconds
*Environment*: {results.get('environment', 'UAT')}
*Executed*: {datetime.now().isoformat()}

h3. Step Results
{self._format_step_results(results.get('step_results', []))}
        """
    
    def _format_step_results(self, step_results: List[Dict]) -> str:
        """Format step results as JIRA table"""
        if not step_results:
            return "No step results available"
        
        rows = ["||Step||Status||Duration||"]
        for step in step_results:
            status_icon = "(/) " if step.get("status") == "PASSED" else "(x) "
            rows.append(
                f"|{step.get('step_number', '')}|{status_icon}{step.get('status', '')}|{step.get('duration_ms', 0)}ms|"
            )
        return "\n".join(rows)
    
    def _add_execution_comment(
        self,
        issue_key: str,
        results: Dict[str, Any],
        evidence_links: List[str]
    ):
        """Add detailed comment to execution issue"""
        url = f"{self.api_base}/issue/{issue_key}/comment"
        
        evidence_section = "\n".join([f"* [{link}]" for link in evidence_links])
        
        comment_body = f"""
h3. Detailed Execution Results

*Run ID*: {results.get('run_id', 'N/A')}
*AI Translation Hash*: {results.get('ai_translation_hash', 'N/A')}
*App Version*: {results.get('app_version', 'N/A')}

h4. Evidence
{evidence_section}

h4. Execution Metadata
{{code:json}}
{json.dumps(results.get('metadata', {}), indent=2)}
{{code}}
        """
        
        payload = {"body": comment_body}
        self.session.post(url, json=payload)
    
    def update_test_case_status(self, issue_key: str, status: str):
        """
        Update the status of a test case
        Requires appropriate workflow transitions
        """
        # First, get available transitions
        url = f"{self.api_base}/issue/{issue_key}/transitions"
        response = self.session.get(url)
        response.raise_for_status()
        
        transitions = response.json().get("transitions", [])
        target_transition = None
        
        for t in transitions:
            if t.get("name", "").lower() == status.lower():
                target_transition = t
                break
        
        if target_transition:
            payload = {"transition": {"id": target_transition["id"]}}
            self.session.post(url, json=payload)
