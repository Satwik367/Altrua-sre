
file_path = r"E:\altrua-sre\backend\app\services\cloud_discovery.py"
with open(file_path, "r") as f: content = f.read()

target = """    credentials = db.query(CloudCredential).filter(CloudCredential.user_id == user_id).all()"""
replacement = """    # Deduplicate existing servers before discovery
    servers = db.query(Server).all()
    seen = set()
    for s in servers:
        if s.instance_id in seen:
            db.delete(s)
        else:
            seen.add(s.instance_id)
    db.commit()

    credentials = db.query(CloudCredential).filter(CloudCredential.user_id == user_id).all()"""

content = content.replace(target, replacement)
with open(file_path, "w") as f: f.write(content)
print("Updated cloud_discovery.py")

