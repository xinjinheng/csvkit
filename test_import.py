import sys
import os

# Redirect stdout and stderr to a file
with open('test_import.log', 'w') as f:
    sys.stdout = f
    sys.stderr = f
    
    try:
        print('Python path:', sys.path)
        
        # Add the project root to the Python path
        sys.path.insert(0, os.path.abspath('.'))
        print('Updated Python path:', sys.path)
        
        # Try to import csvkit
        import csvkit
        print('csvkit imported successfully')
        
        # Try to import CSVJoin
        from csvkit.utilities.csvjoin import CSVJoin
        print('CSVJoin imported successfully')
        
    except Exception as e:
        print(f'Error: {type(e).__name__}: {e}')
        import traceback
        traceback.print_exc()

# Restore stdout and stderr
sys.stdout = sys.__stdout__
sys.stderr = sys.__stderr__

print('Test completed. Check test_import.log for details.')
