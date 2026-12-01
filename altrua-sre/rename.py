import os
import glob
import re

files_to_check = glob.glob(r"E:\aether-enterprise\frontend\src\*.jsx") + \
                 glob.glob(r"E:\aether-enterprise\backend\app\*.py") + \
                 glob.glob(r"E:\aether-enterprise\backend\app\api\*.py") + \
                 [r"E:\aether-enterprise\frontend\index.html"]

replacements = [
    ("AetherSRE", "Altrua SRE"),
    ("Aether", "Altrua"),
    ("aether.local", "altrua.local"),
    ("aether-recovery-", "altrua-recovery-"),
    ("aether-enterprise", "altrua-sre")
]

for filepath in files_to_check:
    if not os.path.exists(filepath): continue
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
        
    original_content = content
    
    for old, new in replacements:
        # Case insensitive replace but keep original casing for the new word if possible, 
        # actually since I listed the exact cases above, standard replace is safer to preserve casing.
        content = content.replace(old, new)
        content = content.replace(old.lower(), new.lower())
        
    if content != original_content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Updated: {filepath}")

print("Branding update complete.")
