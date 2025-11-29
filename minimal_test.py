#!/usr/bin/env python

import sys
import os

# Add the csvkit directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Testing module imports...")

try:
    import agate
    print("agate imported successfully!")
except ImportError as e:
    print(f"Error importing agate: {e}")

try:
    from csvkit.cli import CSVKitUtility
    print("CSVKitUtility imported successfully!")
except ImportError as e:
    print(f"Error importing CSVKitUtility: {e}")

try:
    from csvkit.utilities.csvvalidate import CSVValidate
    print("CSVValidate imported successfully!")
except ImportError as e:
    print(f"Error importing CSVValidate: {e}")

print("Test completed.")
