from fastapi import FastAPI
from app.api.routes.queue import router as queue_router
from app.api.routes.admission import router as admission_router

app = FastAPI(title="Shared FIFO Ticket Server")
app.include_router(queue_router, prefix="/queue", tags=["queue"])
app.include_router(admission_router, prefix="/admission", tags=["admission"])

@app.get("/health")
async def health():
    return {"status": "ok"}
