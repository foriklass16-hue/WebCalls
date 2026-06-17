import os
import json
import asyncio
import websockets
import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from dotenv import load_dotenv

load_dotenv()
app = FastAPI(title="VoiceCall Server")

SSO_API_URL = os.getenv("SSO_API_URL", "http://localhost:8002")
SSO_CLIENT_ID = os.getenv("SSO_CLIENT_ID", "voicecall_app")
SSO_CLIENT_SECRET = os.getenv("SSO_CLIENT_SECRET", "")
SSO_SCOPES = os.getenv("SSO_SCOPES", "profile,contacts").split(",")

rooms = {}

@app.get("/", response_class=HTMLResponse)
async def get_index():
    html_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/api/config")
async def get_public_config():
    return {
        "sso_url": SSO_API_URL,
        "client_id": SSO_CLIENT_ID,
        "scopes": SSO_SCOPES
    }

@app.post("/sso/request")
async def sso_request(request: Request):
    body = await request.json()
    body["client_id"] = SSO_CLIENT_ID
    body["client_secret"] = SSO_CLIENT_SECRET
    body["scopes"] = SSO_SCOPES
    
    async with httpx.AsyncClient() as client:
        try:
            res = await client.post(f"{SSO_API_URL}/api/sso/request", json=body, timeout=10)
            return JSONResponse(content=res.json(), status_code=res.status_code)
        except httpx.RequestError as e:
            raise HTTPException(status_code=500, detail=f"SSO unavailable: {str(e)}")

@app.websocket("/sso/ws/{session_id}")
async def sso_ws_proxy(websocket: WebSocket, session_id: str):
    await websocket.accept()
    sso_ws_url = f"{SSO_API_URL.replace('http', 'ws')}/api/sso/ws/{session_id}?client_secret={SSO_CLIENT_SECRET}"
    
    try:
        async with websockets.connect(sso_ws_url) as sso_ws:
            async def forward_to_client():
                try:
                    async for message in sso_ws:
                        await websocket.send_text(message)
                except Exception:
                    pass
                    
            async def forward_to_sso():
                try:
                    async for message in websocket.iter_text():
                        await sso_ws.send(message)
                except Exception:
                    pass
                    
            await asyncio.wait(
                [asyncio.create_task(forward_to_client()), asyncio.create_task(forward_to_sso())],
                return_when=asyncio.FIRST_COMPLETED,
            )
    except Exception as e:
        await websocket.close(code=1011, reason=str(e))

@app.get("/api/contacts")
async def get_contacts(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        raise HTTPException(status_code=401, detail="No token")
    
    async with httpx.AsyncClient() as client:
        res = await client.get(
            f"{SSO_API_URL}/api/contacts",
            headers={"Authorization": auth_header},
            timeout=10
        )
        return JSONResponse(content=res.json(), status_code=res.status_code)

@app.websocket("/ws/{call_id}")
async def websocket_endpoint(websocket: WebSocket, call_id: str):
    await websocket.accept()
    
    if call_id not in rooms:
        rooms[call_id] = []
    rooms[call_id].append(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            for client in rooms[call_id]:
                if client != websocket:
                    await client.send_text(data)
    except WebSocketDisconnect:
        if websocket in rooms[call_id]:
            rooms[call_id].remove(websocket)
        if not rooms.get(call_id):
            rooms.pop(call_id, None)
