#!/usr/bin/env python3
"""
Property test runner for Safe-Plate backend.
Runs property-based tests with appropriate configuration.
"""

import subprocess
import sys
import os

def run_property_tests():
    """Run property-based tests with Hypothesis configuration."""
    
    # Change to backend directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Set environment variables for testing
    env = os.environ.copy()
    env['PYTHONPATH'] = '.'
    
    # Run pytest with property test markers
    cmd = [
        sys.executable, '-m', 'pytest',
        'tests/property/',
        '-m', 'property',
        '-v',
        '--tb=short',
        '--color=yes'
    ]
    
    print("Running property-based tests for Safe-Plate backend...")
    print(f"Command: {' '.join(cmd)}")
    print("-" * 60)
    
    try:
        result = subprocess.run(cmd, env=env, check=False)
        return result.returncode
    except KeyboardInterrupt:
        print("\nProperty tests interrupted by user.")
        return 1
    except Exception as e:
        print(f"Error running property tests: {e}")
        return 1

if __name__ == "__main__":
    exit_code = run_property_tests()
    sys.exit(exit_code)