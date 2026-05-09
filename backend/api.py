import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, FileResponse
from typing import List
import os
import json

app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 웹훅 상태 저장
stream_status = {
    "is_live": False,
    "path": ""
}

# WebSocket 연결 관리자
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                pass

manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def index():
    return FileResponse(os.path.join(BASE_DIR, "templates", "index.html"))

@app.post("/webhook/ready")
async def webhook_ready(request: Request):
    data = await request.json()
    stream_status["is_live"] = True
    stream_status["path"] = data.get("path", "")
    print(f"[API] Stream is READY: {stream_status['path']}")
    return {"status": "ok"}

@app.post("/webhook/notready")
async def webhook_notready(request: Request):
    data = await request.json()
    stream_status["is_live"] = False
    print(f"[API] Stream is NOT READY")
    return {"status": "ok"}

@app.get("/api/status")
async def get_status():
    return stream_status

# 채팅 웹소켓 엔드포인트
@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # 받은 JSON 문자열(사용자이름, 텍스트)을 모든 클라이언트에게 브로드캐스트
            await manager.broadcast(data)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

def run_server(port=8080):
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")

if __name__ == "__main__":
    run_server()
