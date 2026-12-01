
file_path = r"E:\altrua-sre\backend\app\api\cloud.py"
with open(file_path, "r") as f: content = f.read()

guard = """    if server.status == "RUNNING":
        raise HTTPException(status_code=400, detail="Cannot delete a running server")
        
    from app.models.incident import Incident"""

content = content.replace("    from app.models.incident import Incident", guard)

with open(file_path, "w") as f: f.write(content)
print("Updated cloud.py")

