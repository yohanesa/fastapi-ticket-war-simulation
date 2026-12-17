from fastapi import APIRouter,HTTPException,Request,Response
from fastapi.responses import StreamingResponse
from app.core.config import COOKIE_SECURE
from app.services.ticket_server import post,open_stream
router=APIRouter()

def set_cookie(response,name,value,max_age):
    response.set_cookie(name,value,max_age=max_age,httponly=True,secure=COOKIE_SECURE,samesite="lax",path="/")

@router.post("/join")
async def join(response:Response):
    upstream=await post("/queue/join",{})
    if upstream.status_code!=200: raise HTTPException(502,"Queue server error")
    data=upstream.json(); set_cookie(response,"queue_id",data["queue_id"],3600)
    return {"status":data["status"]}

@router.get("/events")
async def events(request:Request):
    qid=request.cookies.get("queue_id")
    if not qid: raise HTTPException(401,"Join the queue first")
    client,upstream=await open_stream(f"/queue/events/{qid}")
    async def relay():
        try:
            async for chunk in upstream.aiter_raw():
                if await request.is_disconnected(): break
                yield chunk
        finally:
            await upstream.aclose(); await client.aclose()
    return StreamingResponse(relay(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
