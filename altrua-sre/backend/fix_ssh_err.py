
file_path = r"E:\altrua-sre\backend\app\api\incidents.py"
with open(file_path, "r") as f: content = f.read()
content = content.replace(
    "result_message = f\"Failed to execute playbook over SSH: {str(ex)}\"",
    "result_message = \"\""
)
with open(file_path, "w") as f: f.write(content)
print("Updated incidents.py successfully")

