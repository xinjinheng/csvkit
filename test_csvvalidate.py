#!/usr/bin/env python

import sys
import os
import io

# Add the csvkit directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from csvkit.utilities.csvvalidate import CSVValidate

# Redirect stdout and stderr
old_stdout = sys.stdout
old_stderr = sys.stderr
sys.stdout = io.StringIO()
sys.stderr = io.StringIO()

# Test with iris.csv
try:
    utility = CSVValidate(args=['examples/iris.csv'])
    utility.run()
    print("Test completed successfully!")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    # Restore stdout and stderr
    sys.stdout.seek(0)
    sys.stderr.seek(0)
    print("STDOUT:")
    print(sys.stdout.read())
    print("STDERR:")
    print(sys.stderr.read())
    sys.stdout = old_stdout
    sys.stderr = old_stderr