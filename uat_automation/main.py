"""
Main Entry Point
CLI interface for the UAT automation framework
"""
import asyncio
import argparse
import json
import sys
from pathlib import Path

import structlog

from .config.settings import load_settings
from .orchestrator import TestOrchestrator


# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="UAT Automation Framework for Financial Crimes Compliance"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        default="config/settings.yaml",
        help="Path to configuration file"
    )
    
    parser.add_argument(
        "--env-file",
        type=str,
        default=".env",
        help="Path to environment file"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Run single test case
    run_parser = subparsers.add_parser("run", help="Run a single test case")
    run_parser.add_argument(
        "test_case",
        type=str,
        help="JIRA issue key of the test case"
    )
    run_parser.add_argument(
        "--skip-review",
        action="store_true",
        help="Skip human review requirement"
    )
    
    # Run test suite
    suite_parser = subparsers.add_parser("suite", help="Run a test suite")
    suite_parser.add_argument(
        "--jql",
        type=str,
        help="JQL query to select test cases"
    )
    suite_parser.add_argument(
        "--keys",
        type=str,
        nargs="+",
        help="Specific test case keys to run"
    )
    suite_parser.add_argument(
        "--skip-review",
        action="store_true",
        help="Skip human review requirement"
    )
    suite_parser.add_argument(
        "--parallel",
        action="store_true",
        help="Run tests in parallel"
    )
    suite_parser.add_argument(
        "--max-parallel",
        type=int,
        default=3,
        help="Maximum parallel test executions"
    )
    
    # Translate only (no execution)
    translate_parser = subparsers.add_parser("translate", help="Translate test case without execution")
    translate_parser.add_argument(
        "test_case",
        type=str,
        help="JIRA issue key of the test case"
    )
    translate_parser.add_argument(
        "--output",
        type=str,
        help="Output file for translated test plan"
    )
    
    # Validate test plan
    validate_parser = subparsers.add_parser("validate", help="Validate a test plan file")
    validate_parser.add_argument(
        "plan_file",
        type=str,
        help="Path to test plan JSON file"
    )
    
    return parser.parse_args()


async def run_single_test(orchestrator: TestOrchestrator, test_case: str, skip_review: bool):
    """Run a single test case"""
    logger.info("Running single test case", test_case=test_case)
    result = await orchestrator.run_test_case(test_case, skip_review)
    print(json.dumps(result, indent=2, default=str))
    return 0 if result["status"] == "PASSED" else 1


async def run_test_suite(
    orchestrator: TestOrchestrator,
    jql: str,
    keys: list,
    skip_review: bool,
    parallel: bool,
    max_parallel: int
):
    """Run a test suite"""
    logger.info("Running test suite")
    result = await orchestrator.run_test_suite(
        jql=jql,
        test_case_keys=keys,
        skip_review=skip_review,
        parallel=parallel,
        max_parallel=max_parallel
    )
    print(json.dumps(result, indent=2, default=str))
    return 0 if result["failed"] == 0 and result["errors"] == 0 else 1


async def translate_test_case(orchestrator: TestOrchestrator, test_case: str, output: str):
    """Translate a test case without execution"""
    logger.info("Translating test case", test_case=test_case)
    
    tc = orchestrator.jira_connector.get_test_case(test_case)
    translation = orchestrator.translator.translate(tc, orchestrator.settings.environment)
    
    result = {
        "success": translation.success,
        "confidence_score": translation.confidence_score,
        "requires_review": translation.requires_review,
        "review_notes": translation.review_notes,
        "test_plan": translation.test_plan
    }
    
    if output:
        with open(output, "w") as f:
            json.dump(result, f, indent=2, default=str)
        logger.info("Test plan saved", output=output)
    else:
        print(json.dumps(result, indent=2, default=str))
    
    return 0 if translation.success else 1


def validate_test_plan(plan_file: str):
    """Validate a test plan file"""
    from .schemas.test_plan_schema import validate_test_plan as validate
    
    with open(plan_file, "r") as f:
        plan = json.load(f)
    
    errors = validate(plan)
    
    if errors:
        print("Validation errors:")
        for error in errors:
            print(f"  - {error}")
        return 1
    else:
        print("Test plan is valid")
        return 0


def main():
    """Main entry point"""
    args = parse_args()
    
    # Load settings
    settings = load_settings(
        config_path=args.config,
        env_file=args.env_file
    )
    
    if args.command == "validate":
        sys.exit(validate_test_plan(args.plan_file))
    
    # Initialize orchestrator
    orchestrator = TestOrchestrator(settings)
    
    # Run appropriate command
    if args.command == "run":
        exit_code = asyncio.run(run_single_test(
            orchestrator,
            args.test_case,
            args.skip_review
        ))
    elif args.command == "suite":
        exit_code = asyncio.run(run_test_suite(
            orchestrator,
            args.jql,
            args.keys,
            args.skip_review,
            args.parallel,
            args.max_parallel
        ))
    elif args.command == "translate":
        exit_code = asyncio.run(translate_test_case(
            orchestrator,
            args.test_case,
            args.output
        ))
    else:
        print("Please specify a command: run, suite, translate, or validate")
        exit_code = 1
    
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
