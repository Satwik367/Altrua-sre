import sys, os, json, uuid, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from google.oauth2 import service_account
from google.cloud import compute_v1

# Load credentials
with open("gcp_key.json", "r") as f:
    key_info = json.load(f)

project_id = "my-capstone-project-510510"
credentials = service_account.Credentials.from_service_account_info(key_info)

print("1. Authenticating with GCP... OK")

# Create instance client
instance_client = compute_v1.InstancesClient(credentials=credentials)
zone = "us-central1-a"
instance_name = f"aether-recovery-{random.randint(100, 999)}"

print(f"2. Creating instance '{instance_name}' in {zone}...")

# Build the instance config
instance = compute_v1.Instance()
instance.name = instance_name
instance.machine_type = f"zones/{zone}/machineTypes/e2-micro"

# Boot disk
disk = compute_v1.AttachedDisk()
disk.auto_delete = True
disk.boot = True
init_params = compute_v1.AttachedDiskInitializeParams()
init_params.source_image = "projects/ubuntu-os-cloud/global/images/family/ubuntu-2404-lts-amd64"
init_params.disk_size_gb = 10
disk.initialize_params = init_params
instance.disks = [disk]

# Network
network_interface = compute_v1.NetworkInterface()
network_interface.name = "global/networks/default"
access_config = compute_v1.AccessConfig()
access_config.name = "External NAT"
access_config.type_ = "ONE_TO_ONE_NAT"
network_interface.access_configs = [access_config]
instance.network_interfaces = [network_interface]

print("3. Calling compute.instances.insert API...")

try:
    operation = instance_client.insert(
        project=project_id,
        zone=zone,
        instance_resource=instance
    )
    print(f"4. Operation started: {operation.name}")
    
    # Wait for completion
    op_client = compute_v1.ZoneOperationsClient(credentials=credentials)
    while operation.status != compute_v1.Operation.Status.DONE:
        operation = op_client.get(
            project=project_id,
            zone=zone,
            operation=operation.name
        )
        print(f"   Status: {operation.status}")
    
    if operation.error:
        print(f"ERROR: {operation.error}")
    else:
        print("5. VM Created! Fetching details...")
        
        new_instance = instance_client.get(
            project=project_id,
            zone=zone,
            instance=instance_name
        )
        
        new_ip = "Pending"
        if new_instance.network_interfaces and new_instance.network_interfaces[0].access_configs:
            new_ip = new_instance.network_interfaces[0].access_configs[0].nat_i_p or "Pending"
        
        print(f"\n=== SUCCESS ===")
        print(f"Instance Name: {instance_name}")
        print(f"Public IP:     {new_ip}")
        print(f"Status:        {new_instance.status}")
        print(f"Zone:          {zone}")
        
except Exception as e:
    print(f"\nERROR: {e}")
