"""
Tests for settings and configuration loading
"""
import os
import tempfile
import pytest
import yaml

from uat_automation.config.settings import load_settings, Settings


class TestSettings:
    """Tests for settings loading"""
    
    def test_default_settings(self):
        """Test that default settings are loaded correctly"""
        settings = Settings()
        
        assert settings.environment == "uat"
        assert settings.browser.headless is True
        assert settings.browser.default_timeout == 30000
        assert settings.evidence.redact_pii is True
    
    def test_load_from_yaml(self):
        """Test loading settings from YAML file"""
        config = {
            "jira": {
                "base_url": "https://test.atlassian.net",
                "project_key": "TEST"
            },
            "browser": {
                "headless": False,
                "slow_mo": 100
            },
            "environment": "qa"
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config, f)
            config_path = f.name
        
        try:
            settings = load_settings(config_path=config_path)
            
            assert settings.jira.base_url == "https://test.atlassian.net"
            assert settings.jira.project_key == "TEST"
            assert settings.browser.headless is False
            assert settings.browser.slow_mo == 100
            assert settings.environment == "qa"
        finally:
            os.unlink(config_path)
    
    def test_env_var_override(self):
        """Test that environment variables override config file"""
        # Set environment variables
        os.environ["JIRA_URL"] = "https://env-override.atlassian.net"
        os.environ["JIRA_PROJECT_KEY"] = "ENV"
        os.environ["OPENAI_API_KEY"] = "test-api-key"
        
        try:
            settings = load_settings()
            
            assert settings.jira.base_url == "https://env-override.atlassian.net"
            assert settings.jira.project_key == "ENV"
            assert settings.openai.api_key == "test-api-key"
        finally:
            # Clean up environment variables
            del os.environ["JIRA_URL"]
            del os.environ["JIRA_PROJECT_KEY"]
            del os.environ["OPENAI_API_KEY"]
    
    def test_load_from_env_file(self):
        """Test loading settings from .env file"""
        env_content = """
JIRA_URL=https://dotenv.atlassian.net
JIRA_USERNAME=test@example.com
JIRA_API_TOKEN=test-token
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write(env_content)
            env_path = f.name
        
        try:
            settings = load_settings(env_file=env_path)
            
            assert settings.jira.base_url == "https://dotenv.atlassian.net"
            assert settings.jira.username == "test@example.com"
            assert settings.jira.api_token == "test-token"
        finally:
            os.unlink(env_path)
