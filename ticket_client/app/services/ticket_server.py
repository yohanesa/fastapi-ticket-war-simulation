import httpx
from app.core.config import TICKET_SERVER_URL

async def post(path,payload):
    async with httpx.AsyncClient(timeout=5) as client:
        return await client.post(f"{TICKET_SERVER_URL}{path}",json=payload)

async def open_stream(path):
    client=httpx.AsyncClient(timeout=None)
    request=client.build_request("GET",f"{TICKET_SERVER_URL}{path}")
    response=await client.send(request,stream=True)
    return client,response
