from typing import Dict, List, Set
from uuid import UUID
import json
from fastapi import WebSocket

class ConnectionManager:
    """Gestiona las conexiones WebSocket activas por usuario."""
    
    def __init__(self):
        # Mapa: usuario_id -> lista de WebSockets
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, usuario_id: str, websocket: WebSocket):
        """Registra una nueva conexión WebSocket."""
        await websocket.accept()
        if usuario_id not in self.active_connections:
            self.active_connections[usuario_id] = []
        self.active_connections[usuario_id].append(websocket)
    
    def disconnect(self, usuario_id: str, websocket: WebSocket):
        """Elimina una conexión WebSocket."""
        if usuario_id in self.active_connections:
            if websocket in self.active_connections[usuario_id]:
                self.active_connections[usuario_id].remove(websocket)
            if not self.active_connections[usuario_id]:
                del self.active_connections[usuario_id]
    
    async def send_to_user(self, usuario_id: str, data: Dict):
        """Envía un mensaje a un usuario específico."""
        usuario_str = str(usuario_id)
        if usuario_str in self.active_connections:
            message = json.dumps(data)
            for connection in self.active_connections[usuario_str]:
                try:
                    await connection.send_text(message)
                except Exception:
                    # Si falla, se podría considerar eliminar la conexión
                    pass

manager = ConnectionManager()
