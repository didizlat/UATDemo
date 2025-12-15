"""
Settings Module
Handles configuration loading and validation
"""
import os
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv


@dataclass
class JiraSettings:
    """JIRA connection settings"""
    base_url: str = ""
    username: str = ""
    api_token: str = ""
    project_key: str = "FCC"
    is_cloud: bool = True
    custom_fields: Dict[str, str] = field(default_factory=dict)


@dataclass
class OpenAISettings:
    """OpenAI API settings"""
    api_key: str = ""
    model: str = "gpt-4-turbo"
    temperature: float = 0.1
    max_tokens: int = 4096


@dataclass
class BrowserSettings:
    """Browser automation settings"""
    headless: bool = True
    slow_mo: int = 0
    default_timeout: int = 30000
    viewport_width: int = 1920
    viewport_height: int = 1080
    record_video: bool = True
    record_trace: bool = True


@dataclass
class EvidenceSettings:
    """Evidence collection settings"""
    evidence_dir: str = "./evidence"
    log_dir: str = "./logs"
    redact_pii: bool = True
    use_ocr: bool = True
    screenshot_on_failure: bool = True
    screenshot_on_success: bool = True


@dataclass
class Settings:
    """Main settings container"""
    jira: JiraSettings = field(default_factory=JiraSettings)
    openai: OpenAISettings = field(default_factory=OpenAISettings)
    browser: BrowserSettings = field(default_factory=BrowserSettings)
    evidence: EvidenceSettings = field(default_factory=EvidenceSettings)
    environment: str = "uat"
    base_url: str = ""
    capability_library_path: str = ""
    selector_registry_path: str = ""


def load_settings(
    config_path: str = None,
    env_file: str = None
) -> Settings:
    """
    Load settings from configuration file and environment variables
    
    Priority (highest to lowest):
    1. Environment variables
    2. Config file
    3. Default values
    """
    # Load environment variables
    if env_file:
        load_dotenv(env_file)
    else:
        load_dotenv()
    
    settings = Settings()
    
    # Load from config file if provided
    if config_path and Path(config_path).exists():
        with open(config_path, "r") as f:
            config = yaml.safe_load(f) or {}
        
        # JIRA settings
        jira_config = config.get("jira", {})
        settings.jira = JiraSettings(
            base_url=jira_config.get("base_url", ""),
            username=jira_config.get("username", ""),
            api_token=jira_config.get("api_token", ""),
            project_key=jira_config.get("project_key", "FCC"),
            is_cloud=jira_config.get("is_cloud", True),
            custom_fields=jira_config.get("custom_fields", {})
        )
        
        # OpenAI settings
        openai_config = config.get("openai", {})
        settings.openai = OpenAISettings(
            api_key=openai_config.get("api_key", ""),
            model=openai_config.get("model", "gpt-4-turbo"),
            temperature=openai_config.get("temperature", 0.1),
            max_tokens=openai_config.get("max_tokens", 4096)
        )
        
        # Browser settings
        browser_config = config.get("browser", {})
        settings.browser = BrowserSettings(
            headless=browser_config.get("headless", True),
            slow_mo=browser_config.get("slow_mo", 0),
            default_timeout=browser_config.get("default_timeout", 30000),
            viewport_width=browser_config.get("viewport_width", 1920),
            viewport_height=browser_config.get("viewport_height", 1080),
            record_video=browser_config.get("record_video", True),
            record_trace=browser_config.get("record_trace", True)
        )
        
        # Evidence settings
        evidence_config = config.get("evidence", {})
        settings.evidence = EvidenceSettings(
            evidence_dir=evidence_config.get("evidence_dir", "./evidence"),
            log_dir=evidence_config.get("log_dir", "./logs"),
            redact_pii=evidence_config.get("redact_pii", True),
            use_ocr=evidence_config.get("use_ocr", True),
            screenshot_on_failure=evidence_config.get("screenshot_on_failure", True),
            screenshot_on_success=evidence_config.get("screenshot_on_success", True)
        )
        
        # General settings
        settings.environment = config.get("environment", "uat")
        settings.base_url = config.get("base_url", "")
        settings.capability_library_path = config.get("capability_library_path", "")
        settings.selector_registry_path = config.get("selector_registry_path", "")
    
    # Override with environment variables
    settings.jira.base_url = os.getenv("JIRA_URL", settings.jira.base_url)
    settings.jira.username = os.getenv("JIRA_USERNAME", settings.jira.username)
    settings.jira.api_token = os.getenv("JIRA_API_TOKEN", settings.jira.api_token)
    settings.jira.project_key = os.getenv("JIRA_PROJECT_KEY", settings.jira.project_key)
    
    settings.openai.api_key = os.getenv("OPENAI_API_KEY", settings.openai.api_key)
    settings.openai.model = os.getenv("OPENAI_MODEL", settings.openai.model)
    
    settings.evidence.evidence_dir = os.getenv("EVIDENCE_DIR", settings.evidence.evidence_dir)
    settings.evidence.log_dir = os.getenv("LOG_DIR", settings.evidence.log_dir)
    
    settings.environment = os.getenv("UAT_ENVIRONMENT", settings.environment)
    settings.base_url = os.getenv("APP_BASE_URL", settings.base_url)
    
    return settings
