"""
Login Page Object
Handles authentication interactions
"""
from typing import Dict
from playwright.async_api import Page

from .base_page import BasePage


class LoginPage(BasePage):
    """
    Page object for the login page
    """
    
    DEFAULT_SELECTORS = {
        "username_input": {"strategy": "data-testid", "value": "username-input"},
        "password_input": {"strategy": "data-testid", "value": "password-input"},
        "login_button": {"strategy": "data-testid", "value": "login-button"},
        "error_message": {"strategy": "data-testid", "value": "login-error"},
        "forgot_password_link": {"strategy": "text", "value": "Forgot Password"},
        "remember_me_checkbox": {"strategy": "data-testid", "value": "remember-me"},
        "mfa_input": {"strategy": "data-testid", "value": "mfa-code-input"},
        "mfa_submit": {"strategy": "data-testid", "value": "mfa-submit-button"}
    }
    
    def __init__(self, page: Page, selectors: Dict = None):
        merged_selectors = {**self.DEFAULT_SELECTORS, **(selectors or {})}
        super().__init__(page, merged_selectors)
    
    async def login(self, username: str, password: str, remember_me: bool = False):
        """
        Perform login with username and password
        """
        await self.fill("username_input", username)
        await self.fill("password_input", password)
        
        if remember_me:
            await self.click("remember_me_checkbox")
        
        await self.click("login_button")
        await self.wait_for_navigation()
    
    async def login_with_mfa(self, username: str, password: str, mfa_code: str):
        """
        Perform login with MFA
        """
        await self.fill("username_input", username)
        await self.fill("password_input", password)
        await self.click("login_button")
        
        # Wait for MFA input
        await self.wait_for_element("mfa_input")
        await self.fill("mfa_input", mfa_code)
        await self.click("mfa_submit")
        await self.wait_for_navigation()
    
    async def get_error_message(self) -> str:
        """Get login error message if present"""
        if await self.is_visible("error_message"):
            return await self.get_text("error_message")
        return ""
    
    async def is_login_page(self) -> bool:
        """Check if currently on login page"""
        return await self.is_visible("login_button")
