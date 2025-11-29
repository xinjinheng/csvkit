#!/usr/bin/env python
import sys
import json
from csvkit.utilities.csvvalidate import CSVValidate

# Create test configuration
test_config = {
    "columns": {
        "name": {
            "required": True,
            "required_message": "Name cannot be empty",
            "min_length": 2,
            "max_length": 100
        },
        "age": {
            "required": True,
            "data_type": "number",
            "data_type_message": "Age must be a number"
        }
    }
}

# Write test configuration to a temporary file
with open('temp_config.json', 'w') as f:
    json.dump(test_config, f)

# Create test CSV data
test_csv = "name,age\nJohn Doe,30\nJane Smith,25\n,30\nBob,abc"

# Write test CSV to a temporary file
with open('temp_data.csv', 'w') as f:
    f.write(test_csv)

# Test the CSVValidate utility
print("Testing CSVValidate...")
print("Configuration:", json.dumps(test_config, indent=2))
print("Test CSV:")
print(test_csv)
print("\n" + "="*50 + "\n")

# Run validation
sys.argv = [
    'csvvalidate',
    'temp_data.csv',
    '--config', 'temp_config.json'
]

try:
    utility = CSVValidate()
    utility.run()
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()