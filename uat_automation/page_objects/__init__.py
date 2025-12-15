"""
Page Objects Module

Provides Page Object Model implementations for the FCC application.
"""

from .base_page import BasePage
from .login_page import LoginPage
from .alert_queue_page import AlertQueuePage
from .alert_detail_page import AlertDetailPage
from .customer_page import CustomerPage
from .sar_filing_page import SARFilingPage
from .reporting_page import ReportingPage

__all__ = [
    "BasePage",
    "LoginPage",
    "AlertQueuePage",
    "AlertDetailPage",
    "CustomerPage",
    "SARFilingPage",
    "ReportingPage"
]
