from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api.routes.queue import router as queue_router
from app.api.routes.admission import router as admission_router
from app.web.routes.pages import router as pages_router
app=FastAPI(title="Ticket War Client")
app.mount("/static",StaticFiles(directory="app/static"),name="static")
app.include_router(queue_router,prefix="/api",tags=["queue"])
app.include_router(admission_router,prefix="/api",tags=["admission"])
app.include_router(pages_router)
@app.get("/health")
async def health(): return {"status":"ok"}
