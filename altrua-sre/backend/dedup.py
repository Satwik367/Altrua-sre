
import sys
sys.path.append(r"E:\altrua-sre\backend")
from app.db.session import SessionLocal
from app.models.cloud import Server
db = SessionLocal()

servers = db.query(Server).all()
seen = set()
for s in servers:
    if s.instance_id in seen:
        db.delete(s)
    else:
        seen.add(s.instance_id)

db.commit()
print("Cleaned up database duplicates.")

