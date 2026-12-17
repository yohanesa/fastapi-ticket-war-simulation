from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    admission_capacity: int = 3
    admission_claim_seconds: int = 60
    checkout_token_seconds: int = 300
    sse_poll_seconds: float = 1.0

settings = Settings()
