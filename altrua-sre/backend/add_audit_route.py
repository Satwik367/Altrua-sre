
file_path = r"E:\altrua-sre\backend\app\api\cloud.py"
with open(file_path, "r") as f: content = f.read()

import re
if "def get_audit_logs" not in content:
    route = """
from app.models.cloud import AuditLog
from pydantic import BaseModel
import datetime

class AuditLogResponse(BaseModel):
    id: str
    action: str
    target_server: str
    timestamp: datetime.datetime

    class Config:
        from_attributes = True

@router.get("/audits", response_model=List[AuditLogResponse])
def get_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    # Reverse to show recent first
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).all()
    return logs
"""
    content += route
    with open(file_path, "w") as f: f.write(content)
    print("Added /audits route to cloud.py")

