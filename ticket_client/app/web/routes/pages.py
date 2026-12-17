from fastapi import APIRouter,HTTPException,Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from app.services.ticket_server import post
router=APIRouter()
templates=Jinja2Templates(directory="app/templates")

@router.get("/",response_class=HTMLResponse)
async def waiting_room(request:Request):
    return templates.TemplateResponse(request=request,name="waiting_room.html",context={})

@router.get("/checkout",response_class=HTMLResponse)
async def checkout(request:Request):
    token=request.cookies.get("admission_token")
    if not token: raise HTTPException(403,"Checkout access denied")
    upstream=await post("/admission/validate",{"token":token})
    if upstream.status_code!=200: raise HTTPException(403,"Admission invalid or expired")
    return templates.TemplateResponse(request=request,name="checkout.html",context={"queue_id":upstream.json()["queue_id"]})
