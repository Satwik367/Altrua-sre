from pydantic import BaseModel
from typing import Optional, List

class CloudCredentialCreate(BaseModel):
    provider: str # 'aws', 'gcp', 'azure'
    access_key: str
    secret_key: str

class CloudCredentialResponse(BaseModel):
    id: str
    provider: str
    access_key: str # We only return this, not the secret
    
    class Config:
        from_attributes = True

class ServerResponse(BaseModel):
    id: str
    instance_id: str
    public_ip: str
    status: str
    credential_id: str
    
    class Config:
        from_attributes = True
