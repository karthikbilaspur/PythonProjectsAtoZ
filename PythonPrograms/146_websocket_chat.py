import json
import logging
from typing import Dict, List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="WebSocket Chat Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Lock this down in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ConnectionManager:
    """Manages active WebSocket connections per room"""
    def __init__(self):
        # room_id -> list of (websocket, username)
        self.active_connections: Dict[str, List[tuple[WebSocket, str]]] = {}

    async def connect(self, websocket: WebSocket, room_id: str, username: str):
        await websocket.accept()
        if room_id not in self.active_connections:
            self.active_connections[room_id] = []
        self.active_connections[room_id].append((websocket, username))
        logger.info(f"{username} joined room {room_id}. Total: {len(self.active_connections[room_id])}")

        # Notify others in room
        await self.broadcast(
            room_id,
            {
                "type": "system",
                "message": f"{username} joined the chat",
                "timestamp": datetime.utcnow().isoformat(),
                "online_count": len(self.active_connections[room_id])
            },
            exclude=websocket
        )

    def disconnect(self, websocket: WebSocket, room_id: str, username: str):
        if room_id in self.active_connections:
            self.active_connections[room_id] = [
                (ws, user) for ws, user in self.active_connections[room_id] if ws!= websocket
            ]
            if not self.active_connections[room_id]:
                del self.active_connections[room_id]
            logger.info(f"{username} left room {room_id}")

    async def broadcast(self, room_id: str, message: dict, exclude: WebSocket = None):
        """Send message to all connections in a room"""
        if room_id in self.active_connections:
            dead_connections = []
            for ws, _ in self.active_connections[room_id]:
                if ws == exclude:
                    continue
                try:
                    await ws.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending to client: {e}")
                    dead_connections.append(ws)

            # Clean up dead connections
            for ws in dead_connections:
                self.active_connections[room_id] = [
                    (w, u) for w, u in self.active_connections[room_id] if w!= ws
                ]

    def get_online_count(self, room_id: str) -> int:
        return len(self.active_connections.get(room_id, []))

    def get_online_users(self, room_id: str) -> List[str]:
        return [user for _, user in self.active_connections.get(room_id, [])]

manager = ConnectionManager()

@app.get("/")
async def get():
    """Simple test client page"""
    return HTMLResponse("""
    <!DOCTYPE html>
    <html>
    <head><title>WebSocket Chat Test</title></head>
    <body>
        <h1>FastAPI WebSocket Chat</h1>
        <div>
            <label>Username: <input id="username" value="user1"/></label>
            <label>Room: <input id="room" value="general"/></label>
            <button onclick="connect()">Connect</button>
            <button onclick="disconnect()">Disconnect</button>
        </div>
        <div>Online: <span id="online">0</span></div>
        <div id="messages" style="height:300px; overflow-y:scroll; border:1px solid #ccc; padding:10px; margin:10px 0;"></div>
        <input id="messageInput" placeholder="Type message..." onkeypress="if(event.key==='Enter') sendMessage()"/>
        <button onclick="sendMessage()">Send</button>
        <button onmousedown="sendTyping(true)" onmouseup="sendTyping(false)">Hold to show typing</button>

        <script>
            let ws = null;
            let username = "";
            let room = "";

            function connect() {
                username = document.getElementById('username').value;
                room = document.getElementById('room').value;
                ws = new WebSocket(`ws://${window.location.host}/ws/${room}?username=${username}`);

                ws.onmessage = (event) => {
                    const data = JSON.parse(event.data);
                    const messages = document.getElementById('messages');

                    if (data.type === 'message') {
                        messages.innerHTML += `<p><b>${data.username}:</b> ${data.message} <small>${new Date(data.timestamp).toLocaleTimeString()}</small></p>`;
                    } else if (data.type === 'system') {
                        messages.innerHTML += `<p><i>${data.message}</i></p>`;
                        document.getElementById('online').innerText = data.online_count;
                    } else if (data.type === 'typing') {
                        if (data.is_typing) {
                            messages.innerHTML += `<p id="typing-${data.username}"><i>${data.username} is typing...</i></p>`;
                        } else {
                            document.getElementById(`typing-${data.username}`)?.remove();
                        }
                    }
                    messages.scrollTop = messages.scrollHeight;
                };

                ws.onclose = () => {
                    document.getElementById('messages').innerHTML += '<p><i>Disconnected</i></p>';
                };
            }

            function disconnect() {
                if (ws) ws.close();
            }

            function sendMessage() {
                const input = document.getElementById('messageInput');
                if (ws && input.value) {
                    ws.send(JSON.stringify({type: 'message', message: input.value}));
                    input.value = '';
                }
            }

            function sendTyping(isTyping) {
                if (ws) {
                    ws.send(JSON.stringify({type: 'typing', is_typing: isTyping}));
                }
            }
        </script>
    </body>
    </html>
    """)

@app.websocket("/ws/{room_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    room_id: str,
    username: str = Query(...) # Required: /ws/general?username=alice
):
    await manager.connect(websocket, room_id, username)
    try:
        while True:
            # Wait for messages from this client
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == "message":
                message = data.get("message", "").strip()
                if not message:
                    continue

                await manager.broadcast(
                    room_id,
                    {
                        "type": "message",
                        "username": username,
                        "message": message,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                )

            elif msg_type == "typing":
                # Broadcast typing indicator to others
                await manager.broadcast(
                    room_id,
                    {
                        "type": "typing",
                        "username": username,
                        "is_typing": data.get("is_typing", False)
                    },
                    exclude=websocket
                )

    except WebSocketDisconnect:
        manager.disconnect(websocket, room_id, username)
        await manager.broadcast(
            room_id,
            {
                "type": "system",
                "message": f"{username} left the chat",
                "timestamp": datetime.utcnow().isoformat(),
                "online_count": manager.get_online_count(room_id)
            }
        )
    except Exception as e:
        logger.error(f"WebSocket error for {username}: {e}")
        manager.disconnect(websocket, room_id, username)

@app.get("/api/rooms/{room_id}/online")
async def get_online(room_id: str):
    """REST endpoint to check who's online"""
    return {
        "room_id": room_id,
        "online_count": manager.get_online_count(room_id),
        "users": manager.get_online_users(room_id)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("146_websocket_chat:app", host="0.0.0.0", port=8000, reload=True)