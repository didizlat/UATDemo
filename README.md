# FCC UAT Automation

Comprehensive documentation for implementing AI-powered User Acceptance Testing (UAT) automation for JSP-based Financial Crimes Compliance tools.

## Overview

This repository contains planning documentation and technical reference guides for building an automated UAT system that:

- Reads test cases from JIRA (supports vanilla issues and test management plugins like Xray/Zephyr)
- Uses AI/LLM to convert natural language test cases into structured, executable test plans
- Executes tests against JSP applications using browser automation (Playwright)
- Reports results back to JIRA with evidence (screenshots, videos, traces)
- Maintains full audit trails for compliance requirements

## Documentation

### [UAT Automation Comprehensive Plan](UAT_Automation_Comprehensive_Plan.md)

The main planning document covering:
- System architecture with 5 core components
- JIRA integration approaches
- AI/LLM "Translator Pattern" for test case interpretation
- Browser automation strategy
- Evidence collection and PII redaction
- 20-week phased implementation plan
- Risk assessment and compliance considerations
- Open questions for stakeholder input

### [Technical Reference Guide](Technical_Reference_Guide.md)

Implementation reference with:
- Python code examples for all major components
- JSON Schema for test plan Intermediate Representation
- Page Object Model templates for Playwright
- PII/PCI redaction module
- Configuration templates (YAML, Docker, GitHub Actions)

## Key Architecture Decisions

The system uses an **AI Translator Pattern** where the LLM converts test cases into a validated Intermediate Representation (IR) rather than directly controlling the browser. This ensures:

- **Reproducibility**: Test executions are deterministic and can be replayed
- **Auditability**: All AI decisions are logged and can be reviewed
- **Compliance**: Critical for Financial Crimes Compliance contexts where test results may need to be defended

## Getting Started

1. Review the [Comprehensive Plan](UAT_Automation_Comprehensive_Plan.md) to understand the architecture
2. Answer the open questions in Section 12 of the plan
3. Use the [Technical Reference Guide](Technical_Reference_Guide.md) as implementation templates
4. Customize configurations for your environment

## License

This documentation is provided for internal use.
