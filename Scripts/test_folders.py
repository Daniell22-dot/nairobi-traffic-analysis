import os

print("Testing folder creation with correct paths")

# Get the current working directory
current_dir = os.getcwd()
print(f"Current directory: {current_dir}")

# List what's in the current directory
print("Contents of current directory:")
try:
    items = os.listdir(current_dir)
    for item in items:
        print(f"  {item}")
except Exception as e:
    print(f"Error listing directory: {e}")

# Create the folder structure
folders_to_create = [
    'data/raw',
    'data/processed', 
    'outputs',
    'databases'
]

print("Creating folders...")
for folder in folders_to_create:
    try:
        os.makedirs(folder, exist_ok=True)
        print(f"Created: {folder}")
    except Exception as e:
        print(f"Error creating {folder}: {e}")

# Verify creation
print("Verifying folders were created...")
for folder in folders_to_create:
    if os.path.exists(folder):
        print(f"Confirmed: {folder} exists")
    else:
        print(f"Missing: {folder}")

print("Folder test completed")