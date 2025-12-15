"""
Alert Detail Page Object
Handles alert detail view interactions for FCC application
"""
from typing import Dict, List, Optional
from playwright.async_api import Page

from .base_page import BasePage


class AlertDetailPage(BasePage):
    """
    Page object for the alert detail page
    """
    
    DEFAULT_SELECTORS = {
        "alert_header": {"strategy": "data-testid", "value": "alert-header"},
        "alert_id": {"strategy": "data-testid", "value": "alert-id-display"},
        "alert_status": {"strategy": "data-testid", "value": "alert-status-badge"},
        "risk_score": {"strategy": "data-testid", "value": "risk-score-display"},
        "customer_link": {"strategy": "data-testid", "value": "customer-profile-link"},
        "transaction_table": {"strategy": "data-testid", "value": "transaction-table"},
        "activity_timeline": {"strategy": "data-testid", "value": "activity-timeline"},
        "notes_section": {"strategy": "data-testid", "value": "notes-section"},
        "add_note_button": {"strategy": "data-testid", "value": "add-note-button"},
        "note_input": {"strategy": "data-testid", "value": "note-input"},
        "save_note_button": {"strategy": "data-testid", "value": "save-note-button"},
        "disposition_dropdown": {"strategy": "data-testid", "value": "disposition-dropdown"},
        "escalate_button": {"strategy": "data-testid", "value": "escalate-button"},
        "close_alert_button": {"strategy": "data-testid", "value": "close-alert-button"},
        "assign_button": {"strategy": "data-testid", "value": "assign-button"},
        "sar_filing_button": {"strategy": "data-testid", "value": "file-sar-button"},
        "documents_tab": {"strategy": "data-testid", "value": "documents-tab"},
        "related_alerts_tab": {"strategy": "data-testid", "value": "related-alerts-tab"},
        "audit_trail_tab": {"strategy": "data-testid", "value": "audit-trail-tab"},
        "confirmation_modal": {"strategy": "data-testid", "value": "confirmation-modal"},
        "confirm_button": {"strategy": "data-testid", "value": "confirm-action-button"},
        "cancel_button": {"strategy": "data-testid", "value": "cancel-action-button"}
    }
    
    def __init__(self, page: Page, selectors: Dict = None):
        merged_selectors = {**self.DEFAULT_SELECTORS, **(selectors or {})}
        super().__init__(page, merged_selectors)
    
    async def get_alert_id(self) -> str:
        """Get the current alert ID"""
        return await self.get_text("alert_id")
    
    async def get_alert_status(self) -> str:
        """Get the current alert status"""
        return await self.get_text("alert_status")
    
    async def get_risk_score(self) -> str:
        """Get the alert risk score"""
        return await self.get_text("risk_score")
    
    async def add_note(self, note_text: str):
        """Add a note to the alert"""
        await self.click("add_note_button")
        await self.wait_for_element("note_input")
        await self.fill("note_input", note_text)
        await self.click("save_note_button")
        await self.wait_for_element("notes_section")
    
    async def set_disposition(self, disposition: str):
        """Set the alert disposition"""
        await self.select_option("disposition_dropdown", disposition)
    
    async def escalate_alert(self, reason: str = None):
        """Escalate the alert"""
        await self.click("escalate_button")
        
        if reason:
            await self.wait_for_element("note_input")
            await self.fill("note_input", reason)
        
        await self.click("confirm_button")
        await self.wait_for_element("alert_status")
    
    async def close_alert(self, disposition: str, notes: str = None):
        """Close the alert with disposition"""
        await self.set_disposition(disposition)
        
        if notes:
            await self.add_note(notes)
        
        await self.click("close_alert_button")
        await self.wait_for_element("confirmation_modal")
        await self.click("confirm_button")
        await self.wait_for_element("alert_status")
    
    async def assign_to(self, user: str):
        """Assign alert to a user"""
        await self.click("assign_button")
        await self.page.locator(f"text={user}").click()
        await self.wait_for_element("alert_header")
    
    async def initiate_sar_filing(self):
        """Start SAR filing process"""
        await self.click("sar_filing_button")
        await self.wait_for_navigation("/sar/")
    
    async def view_customer_profile(self):
        """Navigate to customer profile"""
        await self.click("customer_link")
        await self.wait_for_navigation("/customer/")
    
    async def get_transactions(self) -> List[Dict[str, str]]:
        """Get transaction data from the alert"""
        return await self.get_table_data("[data-testid='transaction-table']")
    
    async def switch_to_tab(self, tab_name: str):
        """Switch to a specific tab"""
        tab_selectors = {
            "documents": "documents_tab",
            "related": "related_alerts_tab",
            "audit": "audit_trail_tab"
        }
        
        selector = tab_selectors.get(tab_name.lower())
        if selector:
            await self.click(selector)
            await self.page.wait_for_load_state("networkidle")
    
    async def get_audit_trail(self) -> List[Dict[str, str]]:
        """Get audit trail entries"""
        await self.switch_to_tab("audit")
        entries = await self.page.locator("[data-testid='audit-entry']").all()
        
        trail = []
        for entry in entries:
            trail.append({
                "timestamp": await entry.locator("[data-testid='audit-timestamp']").text_content() or "",
                "user": await entry.locator("[data-testid='audit-user']").text_content() or "",
                "action": await entry.locator("[data-testid='audit-action']").text_content() or ""
            })
        
        return trail
