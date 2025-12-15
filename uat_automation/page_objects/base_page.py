"""
Base Page Object
Provides common functionality for all page objects
"""
from typing import Optional, List, Dict, Any
from playwright.async_api import Page, Locator


class BasePage:
    """
    Base class for all page objects
    Encapsulates common browser interactions and wait conditions
    """
    
    def __init__(self, page: Page, selectors: Dict[str, Dict] = None):
        self.page = page
        self.selectors = selectors or {}
        self.default_timeout = 30000
    
    async def navigate(self, url: str):
        """Navigate to a URL"""
        await self.page.goto(url, wait_until="networkidle")
    
    async def get_element(self, selector_name: str) -> Locator:
        """Get element using selector from registry"""
        selector_config = self.selectors.get(selector_name, {})
        selector = self._build_selector(selector_config)
        return self.page.locator(selector)
    
    def _build_selector(self, config: Dict) -> str:
        """Build selector string from config"""
        strategy = config.get("strategy", "css")
        value = config.get("value", "")
        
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
    
    async def click(self, selector_name: str, timeout: int = None):
        """Click an element"""
        element = await self.get_element(selector_name)
        await element.click(timeout=timeout or self.default_timeout)
    
    async def fill(self, selector_name: str, text: str, timeout: int = None):
        """Fill text into an input"""
        element = await self.get_element(selector_name)
        await element.fill(text, timeout=timeout or self.default_timeout)
    
    async def select_option(self, selector_name: str, value: str, timeout: int = None):
        """Select option from dropdown"""
        element = await self.get_element(selector_name)
        await element.select_option(value, timeout=timeout or self.default_timeout)
    
    async def get_text(self, selector_name: str) -> str:
        """Get text content of element"""
        element = await self.get_element(selector_name)
        return await element.text_content() or ""
    
    async def get_value(self, selector_name: str) -> str:
        """Get input value"""
        element = await self.get_element(selector_name)
        return await element.input_value()
    
    async def is_visible(self, selector_name: str, timeout: int = None) -> bool:
        """Check if element is visible"""
        try:
            element = await self.get_element(selector_name)
            await element.wait_for(state="visible", timeout=timeout or 5000)
            return True
        except Exception:
            return False
    
    async def wait_for_element(
        self,
        selector_name: str,
        state: str = "visible",
        timeout: int = None
    ):
        """Wait for element to reach a state"""
        element = await self.get_element(selector_name)
        await element.wait_for(state=state, timeout=timeout or self.default_timeout)
    
    async def wait_for_navigation(self, url_pattern: str = None, timeout: int = None):
        """Wait for navigation to complete"""
        if url_pattern:
            await self.page.wait_for_url(f"**{url_pattern}**", timeout=timeout or self.default_timeout)
        else:
            await self.page.wait_for_load_state("networkidle", timeout=timeout or self.default_timeout)
    
    async def screenshot(self, path: str, full_page: bool = True):
        """Take a screenshot"""
        await self.page.screenshot(path=path, full_page=full_page)
    
    async def get_table_data(self, table_selector: str) -> List[Dict[str, str]]:
        """Extract data from a table"""
        table = self.page.locator(table_selector)
        
        # Get headers
        headers = await table.locator("thead th").all_text_contents()
        
        # Get rows
        rows = await table.locator("tbody tr").all()
        data = []
        
        for row in rows:
            cells = await row.locator("td").all_text_contents()
            row_data = {headers[i]: cells[i] for i in range(min(len(headers), len(cells)))}
            data.append(row_data)
        
        return data
    
    async def assert_text_contains(self, selector_name: str, expected: str):
        """Assert element text contains expected value"""
        text = await self.get_text(selector_name)
        assert expected in text, f"Expected '{expected}' in '{text}'"
    
    async def assert_element_visible(self, selector_name: str):
        """Assert element is visible"""
        visible = await self.is_visible(selector_name)
        assert visible, f"Element '{selector_name}' is not visible"
    
    async def assert_url_contains(self, expected: str):
        """Assert current URL contains expected value"""
        current_url = self.page.url
        assert expected in current_url, f"Expected '{expected}' in URL '{current_url}'"
