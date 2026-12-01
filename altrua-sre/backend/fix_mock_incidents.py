
file_path = r"E:\altrua-sre\backend\app\api\incidents.py"
with open(file_path, "r") as f: content = f.read()

content = content.replace("    generate_mock_incidents(db)\n", "")

with open(file_path, "w") as f: f.write(content)
print("Removed generate_mock_incidents from GET route")

