import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath('.'))

# Import the test class and unittest
from tests.test_utilities.test_csvjoin import TestCSVJoin
import unittest

# Create a test suite with only one test method
suite = unittest.TestSuite()
suite.addTest(TestCSVJoin('test_sequential'))

# Run the test with verbose output
runner = unittest.TextTestRunner(verbosity=2)
result = runner.run(suite)

# Print the result
print(f"Tests run: {result.testsRun}")
print(f"Failures: {len(result.failures)}")
print(f"Errors: {len(result.errors)}")

# Print failure details
if result.failures:
    print("\nFailure details:")
    for failure in result.failures:
        print(f"\nTest: {failure[0]}")
        print(f"Error: {failure[1]}")

# Print error details
if result.errors:
    print("\nError details:")
    for error in result.errors:
        print(f"\nTest: {error[0]}")
        print(f"Error: {error[1]}")
