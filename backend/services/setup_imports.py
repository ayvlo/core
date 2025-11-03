"""Script to update imports after moving to backend/services."""
import os
import re
from pathlib import Path

# Service import mappings
IMPORT_MAPPINGS = {
    r'from anomaly_detection\.': 'from backend.services.anomaly_detection.',
    r'from causal_inference\.': 'from backend.services.causal_inference.',
    r'from autonomous_action\.': 'from backend.services.autonomous_action.',
    r'from nl2sql\.': 'from backend.services.nl2sql.',
    r'from learning\.': 'from backend.services.learning.',
    r'from streaming\.': 'from backend.services.streaming.',
    r'from batch\.': 'from backend.services.batch.',
    r'from utils\.': 'from backend.utils.',
    r'from config\.': 'from backend.config.',
}

def update_imports_in_file(file_path):
    """Update imports in a single file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Apply replacements
        for old_pattern, new_pattern in IMPORT_MAPPINGS.items():
            content = re.sub(old_pattern, new_pattern, content)
        
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        return False
    except Exception as e:
        print(f"Error updating {file_path}: {e}")
        return False

def update_all_imports():
    """Update imports in all Python files."""
    services_dir = Path(__file__).parent
    
    updated_count = 0
    for py_file in services_dir.rglob('*.py'):
        if update_imports_in_file(py_file):
            updated_count += 1
            print(f"Updated: {py_file}")
    
    print(f"\nUpdated {updated_count} files")

if __name__ == '__main__':
    update_all_imports()

