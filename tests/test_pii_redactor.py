"""
Tests for PII redaction functionality
"""
import pytest
from uat_automation.evidence.pii_redactor import PIIRedactor


class TestPIIRedactor:
    """Tests for PII redaction"""
    
    @pytest.fixture
    def redactor(self):
        """Create a PIIRedactor instance"""
        return PIIRedactor()
    
    def test_redact_ssn(self, redactor):
        """Test SSN redaction"""
        text = "Customer SSN is 123-45-6789"
        redacted, types = redactor.redact_text(text)
        
        assert "123-45-6789" not in redacted
        assert "[REDACTED-SSN]" in redacted
        assert "ssn" in types
    
    def test_redact_credit_card(self, redactor):
        """Test credit card number redaction"""
        text = "Card number: 4111-1111-1111-1111"
        redacted, types = redactor.redact_text(text)
        
        assert "4111-1111-1111-1111" not in redacted
        assert "[REDACTED-CREDIT_CARD]" in redacted
        assert "credit_card" in types
    
    def test_redact_email(self, redactor):
        """Test email redaction"""
        text = "Contact: john.doe@example.com"
        redacted, types = redactor.redact_text(text)
        
        assert "john.doe@example.com" not in redacted
        assert "[REDACTED-EMAIL]" in redacted
        assert "email" in types
    
    def test_redact_phone(self, redactor):
        """Test phone number redaction"""
        text = "Phone: (555) 123-4567"
        redacted, types = redactor.redact_text(text)
        
        assert "123-4567" not in redacted
        assert "[REDACTED-PHONE]" in redacted
        assert "phone" in types
    
    def test_redact_multiple_pii(self, redactor):
        """Test redaction of multiple PII types"""
        text = "SSN: 123-45-6789, Email: test@example.com, Card: 4111-1111-1111-1111"
        redacted, types = redactor.redact_text(text)
        
        assert "123-45-6789" not in redacted
        assert "test@example.com" not in redacted
        assert "4111-1111-1111-1111" not in redacted
        assert len(types) == 3
    
    def test_no_pii_unchanged(self, redactor):
        """Test that text without PII is unchanged"""
        text = "This is a normal text without any sensitive data."
        redacted, types = redactor.redact_text(text)
        
        assert redacted == text
        assert len(types) == 0
    
    def test_redact_json(self, redactor):
        """Test JSON redaction"""
        data = {
            "customer": {
                "name": "John Doe",
                "ssn": "123-45-6789",
                "email": "john@example.com"
            },
            "account": {
                "number": "12345678",
                "password": "secret123"
            }
        }
        
        redacted = redactor.redact_json(data)
        
        assert redacted["customer"]["ssn"] == "[REDACTED]"
        assert redacted["account"]["password"] == "[REDACTED]"
        # Name should be preserved as it's not in sensitive fields
        assert redacted["customer"]["name"] == "John Doe"
    
    def test_custom_patterns(self):
        """Test custom pattern addition"""
        custom_patterns = {
            "employee_id": r"EMP-\d{6}"
        }
        redactor = PIIRedactor(custom_patterns=custom_patterns)
        
        text = "Employee ID: EMP-123456"
        redacted, types = redactor.redact_text(text)
        
        assert "EMP-123456" not in redacted
        assert "[REDACTED-EMPLOYEE_ID]" in redacted
        assert "employee_id" in types
