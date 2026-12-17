from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from app.services.queue_manager import queue_manager
router=APIRouter()

@router.post("/join")
async def join(): return await queue_manager.join()

@router.get("/status/{queue_id}")
async def status(queue_id:str):
    try: return await queue_manager.status(queue_id)
    except KeyError as e: raise HTTPException(404,str(e))

@router.get("/events/{queue_id}")
async def events(queue_id:str,request:Request):
    try: await queue_manager.status(queue_id)
    except KeyError as e: raise HTTPException(404,str(e))
    return StreamingResponse(queue_manager.events(queue_id,request.is_disconnected),media_type="text/event-stream",headers={"Cache-Control":"no-cache","Connection":"keep-alive","X-Accel-Buffering":"no"})
