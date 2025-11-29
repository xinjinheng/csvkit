import subprocess

command = ["python", "minimal_test.py"]
result = subprocess.run(command, capture_output=True, text=True)

print("Stdout:")
print(result.stdout)
print("\nStderr:")
print(result.stderr)
