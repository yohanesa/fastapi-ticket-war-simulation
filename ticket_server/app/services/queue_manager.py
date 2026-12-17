import asyncio, secrets, time, json
from dataclasses import dataclass
from typing import Optional
from app.core.config import settings

@dataclass
class QueueEntry:
    queue_id: str
    sequence: int
    status: str = "WAITING"
    claim_deadline: Optional[float] = None
    token: Optional[str] = None
    token_expires_at: Optional[float] = None

class QueueManager:
    """Single-process demo store. Replace with Redis/database in production."""
    def __init__(self):
        self.entries = {}
        self.tokens = {}
        self.sequence = 1
        self.lock = asyncio.Lock()

    def _active_count(self, now):
        return sum(1 for e in self.entries.values() if
            (e.status == "ADMITTED" and e.claim_deadline and e.claim_deadline > now) or
            (e.status == "TOKEN_ISSUED" and e.token_expires_at and e.token_expires_at > now))

    def _promote(self, now):
        for e in self.entries.values():
            if e.status == "ADMITTED" and e.claim_deadline and now >= e.claim_deadline:
                e.status = "EXPIRED"
            elif e.status == "TOKEN_ISSUED" and e.token_expires_at and now >= e.token_expires_at:
                e.status = "EXPIRED"
                if e.token: self.tokens.pop(e.token, None)
        free = settings.admission_capacity - self._active_count(now)
        waiting = sorted((e for e in self.entries.values() if e.status == "WAITING"), key=lambda e:e.sequence)
        for e in waiting[:max(0, free)]:
            e.status = "ADMITTED"
            e.claim_deadline = now + settings.admission_claim_seconds

    def _status(self, e, now):
        if e.status == "WAITING":
            q = sorted((x for x in self.entries.values() if x.status == "WAITING"), key=lambda x:x.sequence)
            return {"status":e.status, "position":next(i+1 for i,x in enumerate(q) if x.queue_id == e.queue_id)}
        if e.status == "ADMITTED": return {"status":e.status, "claim_seconds_remaining":max(0,int(e.claim_deadline-now))}
        if e.status == "TOKEN_ISSUED": return {"status":e.status, "checkout_seconds_remaining":max(0,int(e.token_expires_at-now))}
        return {"status":e.status}

    async def join(self):
        async with self.lock:
            now=time.time(); self._promote(now)
            qid=secrets.token_urlsafe(24); e=QueueEntry(qid,self.sequence); self.sequence+=1
            self.entries[qid]=e; self._promote(now)
            return {"queue_id":qid, **self._status(e,now)}

    async def status(self, qid):
        async with self.lock:
            e=self.entries.get(qid)
            if not e: raise KeyError("Queue session not found")
            now=time.time(); self._promote(now); return self._status(e,now)

    async def claim(self,qid):
        async with self.lock:
            now=time.time(); self._promote(now); e=self.entries.get(qid)
            if not e: raise KeyError("Queue session not found")
            if e.status=="TOKEN_ISSUED" and e.token and e.token_expires_at and e.token_expires_at>now:
                return e.token,max(1,int(e.token_expires_at-now))
            if e.status!="ADMITTED" or not e.claim_deadline or now>=e.claim_deadline:
                raise ValueError("No active admission. Check queue status.")
            token=secrets.token_urlsafe(32); expiry=now+settings.checkout_token_seconds
            e.status="TOKEN_ISSUED"; e.token=token; e.token_expires_at=expiry; self.tokens[token]=(qid,expiry)
            return token,settings.checkout_token_seconds

    async def validate(self,token):
        async with self.lock:
            now=time.time(); record=self.tokens.get(token)
            if not record: raise ValueError("Invalid admission token")
            qid,expiry=record
            if now>=expiry:
                self.tokens.pop(token,None); e=self.entries.get(qid)
                if e and e.status=="TOKEN_ISSUED": e.status="EXPIRED"
                self._promote(now); raise ValueError("Admission token expired")
            e=self.entries.get(qid)
            if not e or e.status!="TOKEN_ISSUED": raise ValueError("Admission is no longer active")
            return {"valid":True,"queue_id":qid,"expires_in":int(expiry-now)}

    async def complete(self,token):
        async with self.lock:
            record=self.tokens.get(token)
            if not record: raise ValueError("Invalid admission token")
            qid,expiry=record
            if time.time()>=expiry: raise ValueError("Admission token expired")
            e=self.entries.get(qid)
            if not e or e.status!="TOKEN_ISSUED": raise ValueError("Admission is not active")
            e.status="COMPLETED"; self.tokens.pop(token,None); self._promote(time.time())

    async def events(self,qid,disconnected):
        last=None
        while not await disconnected():
            async with self.lock:
                e=self.entries.get(qid)
                if not e:
                    yield "event: error\ndata: Queue session not found\n\n"; return
                now=time.time(); self._promote(now); payload=self._status(e,now)
            encoded=json.dumps(payload,separators=(",",":"))
            if encoded!=last:
                yield f"event: queue_update\ndata: {encoded}\n\n"; last=encoded
            if payload["status"] in ("EXPIRED","COMPLETED"):
                yield f"event: terminal\ndata: {payload['status']}\n\n"; return
            await asyncio.sleep(settings.sse_poll_seconds)

queue_manager=QueueManager()
