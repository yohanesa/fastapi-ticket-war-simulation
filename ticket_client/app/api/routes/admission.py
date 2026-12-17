from fastapi import APIRouter,HTTPException,Request,Response
from app.core.config import COOKIE_SECURE
from app.services.ticket_server import post
router=APIRouter()

def set_cookie(response,name,value,max_age):
    response.set_cookie(name,value,max_age=max_age,httponly=True,secure=COOKIE_SECURE,samesite="lax",path="/")

@router.post("/claim")
async def claim(request:Request,response:Response):
    qid=request.cookies.get("queue_id")
    if not qid: raise HTTPException(401,"Queue session missing")
    upstream=await post("/admission/claim",{"queue_id":qid})
    if upstream.status_code!=200: raise HTTPException(upstream.status_code,upstream.json().get("detail","Claim failed"))
    data=upstream.json(); set_cookie(response,"admission_token",data["token"],data["expires_in"])
    return {"status":"ADMITTED"}

@router.post("/complete")
async def complete(request:Request,response:Response):
    token=request.cookies.get("admission_token")
    if not token: raise HTTPException(403,"Admission token missing")
    upstream=await post("/admission/complete",{"token":token})
    if upstream.status_code!=200: raise HTTPException(upstream.status_code,"Could not complete")
    response.delete_cookie("admission_token",path="/"); response.delete_cookie("queue_id",path="/")
    return {"status":"COMPLETED"}
