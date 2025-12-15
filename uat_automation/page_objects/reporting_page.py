"""
Reporting Page Object
Handles reporting and analytics interactions for FCC application
"""
from typing import Dict, List
from playwright.async_api import Page

from .base_page import BasePage


class ReportingPage(BasePage):
    """
    Page object for the reporting/analytics page
    """
    
    DEFAULT_SELECTORS = {
        "reporting_header": {"strategy": "data-testid", "value": "reporting-header"},
        "report_type_dropdown": {"strategy": "data-testid", "value": "report-type-select"},
        "date_range_from": {"strategy": "data-testid", "value": "report-date-from"},
        "date_range_to": {"strategy": "data-testid", "value": "report-date-to"},
        "generate_report_button": {"strategy": "data-testid", "value": "generate-report"},
        "export_button": {"strategy": "data-testid", "value": "export-report"},
        "report_results": {"strategy": "data-testid", "value": "report-results"},
        "results_table": {"strategy": "data-testid", "value": "report-table"},
        "chart_container": {"strategy": "data-testid", "value": "report-chart"},
        "filter_section": {"strategy": "data-testid", "value": "report-filters"},
        "status_filter": {"strategy": "data-testid", "value": "report-status-filter"},
        "user_filter": {"strategy": "data-testid", "value": "report-user-filter"},
        "team_filter": {"strategy": "data-testid", "value": "report-team-filter"},
        "alert_type_filter": {"strategy": "data-testid", "value": "report-alert-type-filter"},
        "schedule_button": {"strategy": "data-testid", "value": "schedule-report"},
        "schedule_frequency": {"strategy": "data-testid", "value": "schedule-frequency"},
        "schedule_recipients": {"strategy": "data-testid", "value": "schedule-recipients"},
        "save_schedule_button": {"strategy": "data-testid", "value": "save-schedule"},
        "saved_reports_tab": {"strategy": "data-testid", "value": "saved-reports-tab"},
        "scheduled_reports_tab": {"strategy": "data-testid", "value": "scheduled-reports-tab"},
        "loading_indicator": {"strategy": "data-testid", "value": "report-loading"}
    }
    
    # Available report types
    REPORT_TYPES = [
        "alert_summary",
        "sar_filing_summary",
        "analyst_productivity",
        "case_aging",
        "risk_distribution",
        "transaction_volume",
        "compliance_metrics"
    ]
    
    def __init__(self, page: Page, selectors: Dict = None):
        merged_selectors = {**self.DEFAULT_SELECTORS, **(selectors or {})}
        super().__init__(page, merged_selectors)
    
    async def select_report_type(self, report_type: str):
        """Select report type"""
        await self.select_option("report_type_dropdown", report_type)
    
    async def set_date_range(self, date_from: str, date_to: str):
        """Set report date range"""
        await self.fill("date_range_from", date_from)
        await self.fill("date_range_to", date_to)
    
    async def apply_filter(self, filter_name: str, value: str):
        """Apply a filter to the report"""
        filter_selectors = {
            "status": "status_filter",
            "user": "user_filter",
            "team": "team_filter",
            "alert_type": "alert_type_filter"
        }
        
        selector = filter_selectors.get(filter_name)
        if selector:
            await self.select_option(selector, value)
    
    async def generate_report(self):
        """Generate the report"""
        await self.click("generate_report_button")
        
        # Wait for loading to complete
        try:
            await self.wait_for_element("loading_indicator", state="hidden", timeout=60000)
        except Exception:
            pass
        
        await self.wait_for_element("report_results")
    
    async def get_report_data(self) -> List[Dict[str, str]]:
        """Get report data from results table"""
        return await self.get_table_data("[data-testid='report-table']")
    
    async def export_report(self, format: str = "csv"):
        """Export report to file"""
        await self.click("export_button")
        await self.page.locator(f"text={format.upper()}").click()
    
    async def schedule_report(
        self,
        frequency: str,
        recipients: List[str]
    ):
        """Schedule recurring report"""
        await self.click("schedule_button")
        await self.select_option("schedule_frequency", frequency)
        
        recipients_input = await self.get_element("schedule_recipients")
        await recipients_input.fill(",".join(recipients))
        
        await self.click("save_schedule_button")
        await self.page.wait_for_load_state("networkidle")
    
    async def view_saved_reports(self) -> List[Dict[str, str]]:
        """View saved reports"""
        await self.click("saved_reports_tab")
        await self.page.wait_for_load_state("networkidle")
        return await self.get_table_data("[data-testid='saved-reports-table']")
    
    async def view_scheduled_reports(self) -> List[Dict[str, str]]:
        """View scheduled reports"""
        await self.click("scheduled_reports_tab")
        await self.page.wait_for_load_state("networkidle")
        return await self.get_table_data("[data-testid='scheduled-reports-table']")
    
    async def run_standard_report(
        self,
        report_type: str,
        date_from: str,
        date_to: str,
        filters: Dict[str, str] = None
    ) -> List[Dict[str, str]]:
        """Run a standard report with common parameters"""
        await self.select_report_type(report_type)
        await self.set_date_range(date_from, date_to)
        
        if filters:
            for filter_name, value in filters.items():
                await self.apply_filter(filter_name, value)
        
        await self.generate_report()
        return await self.get_report_data()
