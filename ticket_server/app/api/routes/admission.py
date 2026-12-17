from fastapi import APIRouter, HTTPException
from app.schemas.admission import ClaimRequest, TokenRequest
from app.services.queue_manager import queue_manager
router=APIRouter()

@router.post("/claim")
async def claim(body:ClaimRequest):
    try:
        token,ttl=await queue_manager.claim(body.queue_id)
        return {"token":token,"expires_in":ttl}
    except KeyError as e: raise HTTPException(404,str(e))
    except ValueError as e: raise HTTPException(409,str(e))

@router.post("/validate")
async def validate(body:TokenRequest):
    try: return await queue_manager.validate(body.token)
    except ValueError as e: raise HTTPException(401,str(e))

@router.post("/complete")
async def complete(body:TokenRequest):
    try:
        await queue_manager.complete(body.token)
        return {"status":"COMPLETED"}
    except ValueError as e: raise HTTPException(401,str(e))
