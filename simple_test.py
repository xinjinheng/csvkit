#!/usr/bin/env python

import sys
import os

# Add the csvkit directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Importing CSVValidate...")
from csvkit.utilities.csvvalidate import CSVValidate

print("Creating CSVValidate instance...")
utility = CSVValidate(args=['--help'])

print("Parsing arguments...")
print(utility.args)

print("Test completed successfully!")
