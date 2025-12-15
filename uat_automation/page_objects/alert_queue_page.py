"""
Alert Queue Page Object
Handles alert queue interactions for FCC application
"""
from typing import Dict, List, Optional
from playwright.async_api import Page

from .base_page import BasePage


class AlertQueuePage(BasePage):
    """
    Page object for the alert queue page
    """
    
    DEFAULT_SELECTORS = {
        "alert_table": {"strategy": "data-testid", "value": "alert-queue-table"},
        "alert_row": {"strategy": "css", "value": "[data-testid='alert-row']"},
        "alert_id_column": {"strategy": "css", "value": "[data-testid='alert-id']"},
        "customer_name_column": {"strategy": "css", "value": "[data-testid='customer-name']"},
        "alert_type_column": {"strategy": "css", "value": "[data-testid='alert-type']"},
        "risk_score_column": {"strategy": "css", "value": "[data-testid='risk-score']"},
        "status_column": {"strategy": "css", "value": "[data-testid='alert-status']"},
        "assigned_to_column": {"strategy": "css", "value": "[data-testid='assigned-to']"},
        "search_input": {"strategy": "data-testid", "value": "alert-search"},
        "filter_dropdown": {"strategy": "data-testid", "value": "alert-filter"},
        "status_filter": {"strategy": "data-testid", "value": "status-filter"},
        "date_range_filter": {"strategy": "data-testid", "value": "date-range-filter"},
        "refresh_button": {"strategy": "data-testid", "value": "refresh-queue"},
        "export_button": {"strategy": "data-testid", "value": "export-alerts"},
        "bulk_action_dropdown": {"strategy": "data-testid", "value": "bulk-actions"},
        "select_all_checkbox": {"strategy": "data-testid", "value": "select-all-alerts"},
        "pagination_next": {"strategy": "data-testid", "value": "pagination-next"},
        "pagination_prev": {"strategy": "data-testid", "value": "pagination-prev"},
        "page_size_dropdown": {"strategy": "data-testid", "value": "page-size"},
        "total_count": {"strategy": "data-testid", "value": "total-alert-count"}
    }
    
    def __init__(self, page: Page, selectors: Dict = None):
        merged_selectors = {**self.DEFAULT_SELECTORS, **(selectors or {})}
        super().__init__(page, merged_selectors)
    
    async def search_alerts(self, query: str):
        """Search for alerts"""
        await self.fill("search_input", query)
        await self.page.keyboard.press("Enter")
        await self.wait_for_element("alert_table")
    
    async def filter_by_status(self, status: str):
        """Filter alerts by status"""
        await self.select_option("status_filter", status)
        await self.wait_for_element("alert_table")
    
    async def get_alert_count(self) -> int:
        """Get total number of alerts"""
        count_text = await self.get_text("total_count")
        try:
            return int(count_text.replace(",", ""))
        except ValueError:
            return 0
    
    async def get_alerts(self) -> List[Dict[str, str]]:
        """Get all alerts from the current page"""
        return await self.get_table_data("[data-testid='alert-queue-table']")
    
    async def open_alert(self, alert_id: str):
        """Open a specific alert by ID"""
        alert_link = self.page.locator(f"[data-testid='alert-id']:has-text('{alert_id}')")
        await alert_link.click()
        await self.wait_for_navigation("/alert/")
    
    async def select_alert(self, alert_id: str):
        """Select an alert checkbox"""
        checkbox = self.page.locator(f"[data-testid='alert-row']:has-text('{alert_id}') input[type='checkbox']")
        await checkbox.check()
    
    async def bulk_assign(self, user: str):
        """Bulk assign selected alerts to a user"""
        await self.click("bulk_action_dropdown")
        await self.page.locator("text=Assign To").click()
        await self.page.locator(f"text={user}").click()
    
    async def refresh_queue(self):
        """Refresh the alert queue"""
        await self.click("refresh_button")
        await self.wait_for_element("alert_table")
    
    async def export_alerts(self, format: str = "csv"):
        """Export alerts to file"""
        await self.click("export_button")
        await self.page.locator(f"text={format.upper()}").click()
    
    async def next_page(self):
        """Go to next page of results"""
        await self.click("pagination_next")
        await self.wait_for_element("alert_table")
    
    async def set_page_size(self, size: int):
        """Set number of results per page"""
        await self.select_option("page_size_dropdown", str(size))
        await self.wait_for_element("alert_table")
