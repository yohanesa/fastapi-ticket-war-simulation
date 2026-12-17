from pydantic import BaseModel

class ClaimRequest(BaseModel):
    queue_id: str

class TokenRequest(BaseModel):
    token: str
