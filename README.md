# FCC UAT Automation

AI-powered User Acceptance Testing (UAT) automation framework for JSP-based Financial Crimes Compliance tools.

## Overview

This framework automates UAT by:

- Reading test cases from JIRA (supports vanilla issues and test management plugins like Xray/Zephyr)
- Using AI/LLM to convert natural language test cases into structured, executable test plans
- Executing tests against JSP applications using browser automation (Playwright)
- Reporting results back to JIRA with evidence (screenshots, videos, traces)
- Maintaining full audit trails for compliance requirements

## Quick Start

### Prerequisites

- Python 3.10 or higher
- Node.js (for Playwright)
- Tesseract OCR (for PII detection in screenshots)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/didizlat/UATDemo.git
cd UATDemo
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install Playwright browsers:
```bash
playwright install chromium
playwright install-deps  # Install system dependencies
```

5. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your JIRA and OpenAI credentials
```

6. Update configuration:
```bash
# Edit config/settings.yaml with your application-specific settings
```

### Running Tests

Run a single test case:
```bash
python -m uat_automation.main run FCC-123
```

Run a test suite with JQL:
```bash
python -m uat_automation.main suite --jql "project = FCC AND issuetype = 'Test Case'"
```

Translate a test case without execution:
```bash
python -m uat_automation.main translate FCC-123 --output test_plan.json
```

Validate a test plan:
```bash
python -m uat_automation.main validate test_plan.json
```

### Docker

Build and run with Docker:
```bash
docker-compose up --build
```

Or build manually:
```bash
docker build -t uat-automation .
docker run -v $(pwd)/evidence:/app/evidence -v $(pwd)/logs:/app/logs uat-automation
```

## Project Structure

```
UATDemo/
├── uat_automation/           # Main package
│   ├── connectors/           # JIRA and Xray connectors
│   ├── translator/           # AI translation module
│   ├── executor/             # Playwright browser executor
│   ├── evidence/             # PII redaction and evidence collection
│   ├── reporter/             # JIRA reporting module
│   ├── page_objects/         # Page Object Model implementations
│   ├── schemas/              # JSON schemas for validation
│   ├── config/               # Configuration management
│   ├── orchestrator.py       # Test orchestration
│   └── main.py               # CLI entry point
├── config/                   # Configuration files
│   ├── settings.yaml         # Main configuration
│   ├── capability_library.json  # UI capabilities
│   └── selector_registry.json   # Element selectors
├── tests/                    # Unit tests
├── evidence/                 # Test evidence (generated)
├── logs/                     # Execution logs (generated)
├── .github/workflows/        # CI/CD workflows
├── Dockerfile                # Docker configuration
├── docker-compose.yml        # Docker Compose configuration
├── requirements.txt          # Python dependencies
└── pyproject.toml            # Project configuration
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `JIRA_URL` | JIRA instance URL | Yes |
| `JIRA_USERNAME` | JIRA username/email | Yes |
| `JIRA_API_TOKEN` | JIRA API token | Yes |
| `JIRA_PROJECT_KEY` | JIRA project key | Yes |
| `OPENAI_API_KEY` | OpenAI API key | Yes |
| `APP_BASE_URL` | Application base URL | Yes |
| `UAT_ENVIRONMENT` | Target environment (dev/qa/uat/staging) | No |

### Custom Selectors

Update `config/selector_registry.json` with your application's element selectors. The framework uses a priority-based selector strategy:

1. `data-testid` (preferred)
2. `aria-label`
3. `role`
4. `text`
5. `xpath` (fallback)

### UI Capabilities

Define reusable UI operations in `config/capability_library.json`. These are referenced by the AI translator when converting test cases.

## Documentation

- [UAT Automation Comprehensive Plan](UAT_Automation_Comprehensive_Plan.md) - Architecture and implementation plan
- [Technical Reference Guide](Technical_Reference_Guide.md) - Detailed implementation reference

## Key Architecture Decisions

The system uses an **AI Translator Pattern** where the LLM converts test cases into a validated Intermediate Representation (IR) rather than directly controlling the browser. This ensures:

- **Reproducibility**: Test executions are deterministic and can be replayed
- **Auditability**: All AI decisions are logged and can be reviewed
- **Compliance**: Critical for Financial Crimes Compliance contexts where test results may need to be defended

## Development

### Running Unit Tests

```bash
pytest tests/ -v
```

### Linting

```bash
ruff check uat_automation/
```

### Type Checking

```bash
mypy uat_automation/ --ignore-missing-imports
```

## CI/CD

The GitHub Actions workflow (`.github/workflows/uat-automation.yml`) provides:

- Automated linting and type checking on push/PR
- Unit test execution
- Docker image building
- Scheduled UAT test runs (daily at 6 AM UTC)
- Manual workflow dispatch with environment and JQL inputs

## License

This project is provided for internal use.
