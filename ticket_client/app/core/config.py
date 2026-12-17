import os
TICKET_SERVER_URL=os.getenv("TICKET_SERVER_URL","http://localhost:8000")
COOKIE_SECURE=os.getenv("COOKIE_SECURE","false").lower()=="true"
