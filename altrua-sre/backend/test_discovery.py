import sys
import os

# Add backend directory to sys.path so we can import app
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.session import SessionLocal
from app.services.cloud_discovery import discover_servers
from app.models.user import User
from app.models.cloud import Server, CloudCredential

def main():
    db = SessionLocal()
    user = db.query(User).first()
    
    print("Re-running GCP API Discovery...")
    discover_servers(db, user.id)
    
    # Check servers
    creds = db.query(CloudCredential).filter(CloudCredential.provider == 'gcp').all()
    total_servers = 0
    print("\n--- GCP SERVERS ---")
    for c in creds:
        servers = db.query(Server).filter(Server.credential_id == c.id).all()
        for s in servers:
            print(f"Instance ID: {s.instance_id} | IP: {s.public_ip} | Status: {s.status}")
            total_servers += 1
            
    if total_servers == 0:
        print("\nNo servers found. The API call succeeded, but your friend might not have any active VM instances running in this project!")
    else:
        print(f"\nSUCCESS! Discovered {total_servers} live server(s).")

if __name__ == "__main__":
    main()
