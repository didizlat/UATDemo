"""
Customer Page Object
Handles customer profile interactions for FCC application
"""
from typing import Dict, List
from playwright.async_api import Page

from .base_page import BasePage


class CustomerPage(BasePage):
    """
    Page object for the customer profile page
    """
    
    DEFAULT_SELECTORS = {
        "customer_header": {"strategy": "data-testid", "value": "customer-header"},
        "customer_id": {"strategy": "data-testid", "value": "customer-id"},
        "customer_name": {"strategy": "data-testid", "value": "customer-name"},
        "customer_type": {"strategy": "data-testid", "value": "customer-type"},
        "risk_rating": {"strategy": "data-testid", "value": "customer-risk-rating"},
        "account_status": {"strategy": "data-testid", "value": "account-status"},
        "kyc_status": {"strategy": "data-testid", "value": "kyc-status"},
        "accounts_table": {"strategy": "data-testid", "value": "accounts-table"},
        "transactions_table": {"strategy": "data-testid", "value": "transactions-table"},
        "alerts_table": {"strategy": "data-testid", "value": "customer-alerts-table"},
        "documents_section": {"strategy": "data-testid", "value": "documents-section"},
        "notes_section": {"strategy": "data-testid", "value": "customer-notes"},
        "edit_button": {"strategy": "data-testid", "value": "edit-customer-button"},
        "add_note_button": {"strategy": "data-testid", "value": "add-customer-note"},
        "note_input": {"strategy": "data-testid", "value": "customer-note-input"},
        "save_note_button": {"strategy": "data-testid", "value": "save-customer-note"},
        "upload_document_button": {"strategy": "data-testid", "value": "upload-document"},
        "file_input": {"strategy": "css", "value": "input[type='file']"},
        "search_transactions": {"strategy": "data-testid", "value": "search-transactions"},
        "date_range_filter": {"strategy": "data-testid", "value": "transaction-date-filter"},
        "export_button": {"strategy": "data-testid", "value": "export-customer-data"}
    }
    
    def __init__(self, page: Page, selectors: Dict = None):
        merged_selectors = {**self.DEFAULT_SELECTORS, **(selectors or {})}
        super().__init__(page, merged_selectors)
    
    async def get_customer_id(self) -> str:
        """Get customer ID"""
        return await self.get_text("customer_id")
    
    async def get_customer_name(self) -> str:
        """Get customer name"""
        return await self.get_text("customer_name")
    
    async def get_risk_rating(self) -> str:
        """Get customer risk rating"""
        return await self.get_text("risk_rating")
    
    async def get_kyc_status(self) -> str:
        """Get KYC status"""
        return await self.get_text("kyc_status")
    
    async def get_accounts(self) -> List[Dict[str, str]]:
        """Get customer accounts"""
        return await self.get_table_data("[data-testid='accounts-table']")
    
    async def get_transactions(self, date_range: str = None) -> List[Dict[str, str]]:
        """Get customer transactions"""
        if date_range:
            await self.select_option("date_range_filter", date_range)
            await self.page.wait_for_load_state("networkidle")
        
        return await self.get_table_data("[data-testid='transactions-table']")
    
    async def search_transactions(self, query: str):
        """Search transactions"""
        await self.fill("search_transactions", query)
        await self.page.keyboard.press("Enter")
        await self.page.wait_for_load_state("networkidle")
    
    async def get_alerts(self) -> List[Dict[str, str]]:
        """Get customer alerts"""
        return await self.get_table_data("[data-testid='customer-alerts-table']")
    
    async def add_note(self, note_text: str):
        """Add a note to customer profile"""
        await self.click("add_note_button")
        await self.wait_for_element("note_input")
        await self.fill("note_input", note_text)
        await self.click("save_note_button")
    
    async def upload_document(self, file_path: str, document_type: str = None):
        """Upload a document to customer profile"""
        await self.click("upload_document_button")
        
        file_input = self.page.locator("input[type='file']")
        await file_input.set_input_files(file_path)
        
        if document_type:
            await self.page.locator("[data-testid='document-type-select']").select_option(document_type)
        
        await self.page.locator("[data-testid='upload-confirm']").click()
        await self.page.wait_for_load_state("networkidle")
    
    async def export_customer_data(self, format: str = "pdf"):
        """Export customer data"""
        await self.click("export_button")
        await self.page.locator(f"text={format.upper()}").click()
    
    async def verify_customer_info(self, expected: Dict[str, str]) -> bool:
        """Verify customer information matches expected values"""
        for field, expected_value in expected.items():
            selector = f"customer_{field}" if not field.startswith("customer_") else field
            if selector in self.selectors:
                actual_value = await self.get_text(selector)
                if expected_value not in actual_value:
                    return False
        return True
