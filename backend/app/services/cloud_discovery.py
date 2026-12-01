from sqlalchemy.orm import Session
from app.models.cloud import CloudCredential, Server
import uuid
import random
import json
from google.oauth2 import service_account
from google.cloud import compute_v1

def discover_servers(db: Session, user_id: str):
    """
    Mock cloud discovery engine for most providers, 
    but with REAL integration for GCP!
    """
    credentials = db.query(CloudCredential).filter(CloudCredential.user_id == user_id).all()
    
    new_servers = 0
    for cred in credentials:
        if cred.provider == 'gcp':
            # --- REAL GCP INTEGRATION ---
            try:
                project_id = cred.access_key
                key_info = json.loads(cred.secret_key)
                gcp_creds = service_account.Credentials.from_service_account_info(key_info)
                
                client = compute_v1.InstancesClient(credentials=gcp_creds)
                request = compute_v1.AggregatedListInstancesRequest(project=project_id)
                agg_list = client.aggregated_list(request=request)
                
                live_instance_names = set()

                for zone, response in agg_list:
                    if response.instances:
                        for instance in response.instances:
                            live_instance_names.add(instance.name)
                            public_ip = "No Public IP"
                            if instance.network_interfaces and instance.network_interfaces[0].access_configs:
                                public_ip = instance.network_interfaces[0].access_configs[0].nat_i_p or "No Public IP"
                            
                            # Check if we already have this server in DB
                            existing_server = db.query(Server).filter(
                                Server.credential_id == cred.id, 
                                Server.instance_id == instance.name
                            ).first()
                            
                            if existing_server:
                                # Update existing status
                                existing_server.status = instance.status
                                existing_server.public_ip = public_ip
                            else:
                                # Add new server
                                server = Server(
                                    id=str(uuid.uuid4()),
                                    credential_id=cred.id,
                                    instance_id=instance.name,
                                    public_ip=public_ip,
                                    status=instance.status
                                )
                                db.add(server)
                                new_servers += 1
                
                # Mark servers that are in our DB but no longer in GCP as TERMINATED
                all_gcp_servers = db.query(Server).filter(Server.credential_id == cred.id).all()
                for srv in all_gcp_servers:
                    if srv.instance_id not in live_instance_names:
                        srv.status = "TERMINATED"

                db.commit() # Commit status updates
            except Exception as e:
                print(f"Failed to discover GCP servers: {e}")
                pass
        else:
            # --- MOCK GENERATION FOR AWS/OCI/AZURE ---
            existing = db.query(Server).filter(Server.credential_id == cred.id).count()
            if existing == 0:
                for i in range(3):
                    instance_id_str = f"i-{random.randint(100000, 999999)}"
                    if cred.provider == 'oci':
                        instance_id_str = f"ocid1.instance.oc1..{uuid.uuid4().hex[:16]}"
                    elif cred.provider == 'azure':
                        instance_id_str = f"az-{random.randint(1000, 9999)}"

                    server = Server(
                        id=str(uuid.uuid4()),
                        credential_id=cred.id,
                        instance_id=instance_id_str,
                        public_ip=f"{random.randint(10, 200)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}",
                        status="running"
                    )
                    db.add(server)
                    new_servers += 1
                
    if new_servers > 0:
        db.commit()
