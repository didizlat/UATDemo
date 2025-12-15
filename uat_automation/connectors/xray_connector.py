"""
Xray Connector Module
Handles communication with Xray Test Management REST API
"""
from typing import Dict, List

import requests
from requests.auth import HTTPBasicAuth

from .jira_connector import JiraConfig


class XrayConnector:
    """
    Connector for Xray Test Management REST API
    """
    
    def __init__(self, config: JiraConfig):
        self.config = config
        self.session = requests.Session()
        self.session.auth = HTTPBasicAuth(config.username, config.api_token)
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json"
        })
        self.xray_base = f"{config.base_url}/rest/raven/1.0/api"
    
    def get_test(self, test_key: str) -> Dict:
        """Get test case from Xray"""
        url = f"{self.xray_base}/test/{test_key}"
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()
    
    def get_test_steps(self, test_key: str) -> List[Dict]:
        """Get test steps for a test case"""
        url = f"{self.xray_base}/test/{test_key}/step"
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()
    
    def create_test_execution(self, test_exec_data: Dict) -> str:
        """Create a test execution in Xray"""
        url = f"{self.xray_base}/testexec"
        response = self.session.post(url, json=test_exec_data)
        response.raise_for_status()
        return response.json().get("key")
    
    def import_execution_results(self, results: Dict) -> str:
        """
        Import test execution results in Xray JSON format
        """
        url = f"{self.xray_base}/import/execution"
        response = self.session.post(url, json=results)
        response.raise_for_status()
        return response.json().get("testExecIssue", {}).get("key")
