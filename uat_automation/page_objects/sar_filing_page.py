"""
SAR Filing Page Object
Handles SAR (Suspicious Activity Report) filing interactions
"""
from typing import Dict, List
from playwright.async_api import Page

from .base_page import BasePage


class SARFilingPage(BasePage):
    """
    Page object for the SAR filing page
    """
    
    DEFAULT_SELECTORS = {
        "sar_header": {"strategy": "data-testid", "value": "sar-header"},
        "sar_id": {"strategy": "data-testid", "value": "sar-id"},
        "sar_status": {"strategy": "data-testid", "value": "sar-status"},
        "filing_type_dropdown": {"strategy": "data-testid", "value": "filing-type"},
        "subject_section": {"strategy": "data-testid", "value": "subject-section"},
        "subject_name": {"strategy": "data-testid", "value": "subject-name"},
        "subject_type": {"strategy": "data-testid", "value": "subject-type"},
        "subject_id": {"strategy": "data-testid", "value": "subject-id"},
        "suspicious_activity_section": {"strategy": "data-testid", "value": "suspicious-activity"},
        "activity_type_checkboxes": {"strategy": "css", "value": "[data-testid='activity-type'] input"},
        "activity_date_from": {"strategy": "data-testid", "value": "activity-date-from"},
        "activity_date_to": {"strategy": "data-testid", "value": "activity-date-to"},
        "amount_involved": {"strategy": "data-testid", "value": "amount-involved"},
        "narrative_section": {"strategy": "data-testid", "value": "narrative-section"},
        "narrative_textarea": {"strategy": "data-testid", "value": "narrative-text"},
        "narrative_char_count": {"strategy": "data-testid", "value": "char-count"},
        "supporting_docs_section": {"strategy": "data-testid", "value": "supporting-docs"},
        "upload_doc_button": {"strategy": "data-testid", "value": "upload-sar-doc"},
        "file_input": {"strategy": "css", "value": "input[type='file']"},
        "linked_alerts_section": {"strategy": "data-testid", "value": "linked-alerts"},
        "add_alert_button": {"strategy": "data-testid", "value": "add-linked-alert"},
        "save_draft_button": {"strategy": "data-testid", "value": "save-sar-draft"},
        "submit_review_button": {"strategy": "data-testid", "value": "submit-for-review"},
        "approve_button": {"strategy": "data-testid", "value": "approve-sar"},
        "reject_button": {"strategy": "data-testid", "value": "reject-sar"},
        "file_sar_button": {"strategy": "data-testid", "value": "file-sar"},
        "validation_errors": {"strategy": "data-testid", "value": "validation-errors"},
        "confirmation_modal": {"strategy": "data-testid", "value": "sar-confirmation-modal"},
        "confirm_button": {"strategy": "data-testid", "value": "confirm-sar-action"}
    }
    
    def __init__(self, page: Page, selectors: Dict = None):
        merged_selectors = {**self.DEFAULT_SELECTORS, **(selectors or {})}
        super().__init__(page, merged_selectors)
    
    async def get_sar_id(self) -> str:
        """Get SAR ID"""
        return await self.get_text("sar_id")
    
    async def get_sar_status(self) -> str:
        """Get SAR status"""
        return await self.get_text("sar_status")
    
    async def set_filing_type(self, filing_type: str):
        """Set SAR filing type"""
        await self.select_option("filing_type_dropdown", filing_type)
    
    async def fill_subject_info(self, subject_data: Dict[str, str]):
        """Fill subject information"""
        if "name" in subject_data:
            await self.fill("subject_name", subject_data["name"])
        if "type" in subject_data:
            await self.select_option("subject_type", subject_data["type"])
        if "id" in subject_data:
            await self.fill("subject_id", subject_data["id"])
    
    async def select_activity_types(self, activity_types: List[str]):
        """Select suspicious activity types"""
        for activity_type in activity_types:
            checkbox = self.page.locator(f"[data-testid='activity-type-{activity_type}']")
            await checkbox.check()
    
    async def set_activity_dates(self, date_from: str, date_to: str):
        """Set activity date range"""
        await self.fill("activity_date_from", date_from)
        await self.fill("activity_date_to", date_to)
    
    async def set_amount_involved(self, amount: str):
        """Set amount involved"""
        await self.fill("amount_involved", amount)
    
    async def fill_narrative(self, narrative: str):
        """Fill SAR narrative"""
        await self.fill("narrative_textarea", narrative)
    
    async def get_narrative_char_count(self) -> int:
        """Get current narrative character count"""
        count_text = await self.get_text("narrative_char_count")
        try:
            return int(count_text.split("/")[0].strip())
        except (ValueError, IndexError):
            return 0
    
    async def upload_supporting_document(self, file_path: str):
        """Upload supporting document"""
        await self.click("upload_doc_button")
        file_input = self.page.locator("input[type='file']")
        await file_input.set_input_files(file_path)
        await self.page.wait_for_load_state("networkidle")
    
    async def link_alert(self, alert_id: str):
        """Link an alert to the SAR"""
        await self.click("add_alert_button")
        await self.page.locator("[data-testid='alert-search-input']").fill(alert_id)
        await self.page.locator(f"text={alert_id}").click()
    
    async def save_draft(self):
        """Save SAR as draft"""
        await self.click("save_draft_button")
        await self.page.wait_for_load_state("networkidle")
    
    async def submit_for_review(self):
        """Submit SAR for review"""
        await self.click("submit_review_button")
        await self.wait_for_element("confirmation_modal")
        await self.click("confirm_button")
        await self.page.wait_for_load_state("networkidle")
    
    async def approve_sar(self, comments: str = None):
        """Approve SAR (for reviewers)"""
        if comments:
            await self.page.locator("[data-testid='approval-comments']").fill(comments)
        
        await self.click("approve_button")
        await self.wait_for_element("confirmation_modal")
        await self.click("confirm_button")
    
    async def reject_sar(self, reason: str):
        """Reject SAR (for reviewers)"""
        await self.page.locator("[data-testid='rejection-reason']").fill(reason)
        await self.click("reject_button")
        await self.wait_for_element("confirmation_modal")
        await self.click("confirm_button")
    
    async def file_sar(self):
        """File SAR with FinCEN"""
        await self.click("file_sar_button")
        await self.wait_for_element("confirmation_modal")
        await self.click("confirm_button")
        await self.page.wait_for_load_state("networkidle")
    
    async def get_validation_errors(self) -> List[str]:
        """Get validation errors if any"""
        if await self.is_visible("validation_errors"):
            errors = await self.page.locator("[data-testid='validation-error-item']").all_text_contents()
            return errors
        return []
    
    async def fill_complete_sar(
        self,
        filing_type: str,
        subject_data: Dict[str, str],
        activity_types: List[str],
        date_from: str,
        date_to: str,
        amount: str,
        narrative: str
    ):
        """Fill complete SAR form"""
        await self.set_filing_type(filing_type)
        await self.fill_subject_info(subject_data)
        await self.select_activity_types(activity_types)
        await self.set_activity_dates(date_from, date_to)
        await self.set_amount_involved(amount)
        await self.fill_narrative(narrative)
