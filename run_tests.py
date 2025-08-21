#!/usr/bin/env python3
"""
Test runner for the fitness tracking application.
Runs both Python backend tests and Next.js frontend tests.
"""

import subprocess
import sys
import os
from typing import Optional


def run_command(command: list, cwd: Optional[str] = None, description: str = "") -> bool:
    """Run a command and return True if successful."""
    print(f"\n🔧 {description}")
    print(f"   Running: {' '.join(command)}")
    
    try:
        result = subprocess.run(
            command, 
            cwd=cwd,
            check=True,
            capture_output=False
        )
        print(f"✅ {description} - SUCCESS")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - FAILED with exit code {e.returncode}")
        return False
    except FileNotFoundError:
        print(f"❌ {description} - COMMAND NOT FOUND: {' '.join(command)}")
        return False


def run_python_tests() -> bool:
    """Run Python backend tests using pytest."""
    print("\n" + "="*50)
    print("🐍 PYTHON BACKEND TESTS")
    print("="*50)
    
    # Check if we're in a pipenv environment
    has_pipenv = subprocess.run(['pipenv', '--version'], capture_output=True).returncode == 0
    
    if has_pipenv:
        # Run unit tests
        unit_success = run_command(
            ['pipenv', 'run', 'pytest', 'tests/unit/', '-v', '--tb=short'],
            description="Running Python unit tests"
        )
        
        # Run integration tests  
        integration_success = run_command(
            ['pipenv', 'run', 'pytest', 'tests/integration/', '-v', '--tb=short'],
            description="Running Python integration tests"
        )
        
        # Run all tests with coverage
        coverage_success = run_command(
            ['pipenv', 'run', 'pytest', '--cov=src', '--cov-report=html', '--cov-report=term'],
            description="Running Python tests with coverage"
        )
        
        return unit_success and integration_success
    else:
        print("❌ Pipenv not found. Please install pipenv and run 'pipenv install --dev'")
        return False


def run_frontend_tests() -> bool:
    """Run Next.js frontend tests using Jest."""
    print("\n" + "="*50)
    print("⚛️  NEXT.JS FRONTEND TESTS")
    print("="*50)
    
    frontend_dir = os.path.join(os.getcwd(), 'frontend')
    
    if not os.path.exists(frontend_dir):
        print("❌ Frontend directory not found")
        return False
    
    # Check if node_modules exists
    if not os.path.exists(os.path.join(frontend_dir, 'node_modules')):
        print("📦 Installing frontend dependencies...")
        install_success = run_command(
            ['npm', 'install'],
            cwd=frontend_dir,
            description="Installing frontend dependencies"
        )
        if not install_success:
            return False
    
    # Run tests
    test_success = run_command(
        ['npm', 'test', '--', '--watchAll=false', '--verbose'],
        cwd=frontend_dir,
        description="Running Next.js tests"
    )
    
    # Run tests with coverage
    coverage_success = run_command(
        ['npm', 'run', 'test:coverage', '--', '--watchAll=false'],
        cwd=frontend_dir,
        description="Running Next.js tests with coverage"
    )
    
    return test_success


def run_lint_checks() -> bool:
    """Run linting and type checks."""
    print("\n" + "="*50)
    print("🔍 CODE QUALITY CHECKS")
    print("="*50)
    
    frontend_dir = os.path.join(os.getcwd(), 'frontend')
    
    # Frontend linting
    lint_success = run_command(
        ['npm', 'run', 'lint'],
        cwd=frontend_dir,
        description="Running ESLint on frontend code"
    )
    
    # TypeScript type checking (if tsc is available)
    type_check_success = run_command(
        ['npx', 'tsc', '--noEmit'],
        cwd=frontend_dir,
        description="Running TypeScript type checking"
    )
    
    return lint_success and type_check_success


def main():
    """Main test runner function."""
    print("🧪 FITNESS TRACKING APP - TEST SUITE")
    print("====================================")
    print(f"Working directory: {os.getcwd()}")
    
    results = []
    
    # Run Python tests
    python_success = run_python_tests()
    results.append(("Python Backend Tests", python_success))
    
    # Run frontend tests
    frontend_success = run_frontend_tests()
    results.append(("Frontend Tests", frontend_success))
    
    # Run code quality checks
    lint_success = run_lint_checks()
    results.append(("Code Quality Checks", lint_success))
    
    # Summary
    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    
    all_passed = True
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if not success:
            all_passed = False
    
    print("\n" + "="*50)
    if all_passed:
        print("🎉 ALL TESTS PASSED!")
        print("Your fitness tracking application is ready for deployment.")
    else:
        print("⚠️  SOME TESTS FAILED")
        print("Please review the errors above and fix any issues.")
    
    print("="*50)
    
    # Exit with appropriate code
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()