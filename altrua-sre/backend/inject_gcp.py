import sys
import os
import json
import uuid

# Add backend directory to sys.path so we can import app
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.session import SessionLocal
from app.models.cloud import CloudCredential, Server
from app.services.cloud_discovery import discover_servers
from app.models.user import User

def main():
    db = SessionLocal()
    user = db.query(User).first()
    if not user:
        print("No user found in database.")
        sys.exit(1)
        
    with open("gcp_key.json", "r") as f:
        gcp_json_str = f.read()
        
    print(f"Injecting GCP Credentials for {user.email}...")
    
    cred = CloudCredential(
        id=str(uuid.uuid4()),
        user_id=user.id,
        provider="gcp",
        access_key="my-capstone-project-510510",
        secret_key=gcp_json_str
    )
    db.add(cred)
    db.commit()
    print(f"Saved credential ID: {cred.id}")
    
    print("Running GCP API Discovery...")
    discover_servers(db, user.id)
    
    servers = db.query(Server).filter(Server.credential_id == cred.id).all()
    print(f"\nSUCCESS! Found {len(servers)} live servers in your friend's GCP account.")
    for s in servers:
        print(f"  - Instance ID: {s.instance_id} | IP: {s.public_ip} | Status: {s.status}")

if __name__ == "__main__":
    main()
