import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, update, func, and_

from app.models.system import Notificacion
from app.models.core import Usuario
from app.core.websocket_manager import manager
import asyncio

class NotificacionService:
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
    
    async def _obtener_usuario(self, usuario_id: UUID) -> Optional[Usuario]:
        if not self.db:
            return None
        result = await self.db.execute(select(Usuario).where(Usuario.id_usuario == usuario_id))
        return result.scalar_one_or_none()

    async def enviar_notificacion(
        self,
        usuario_id: UUID,
        titulo: str,
        mensaje: str,
        tipo: str = "INFO",
        referencia_id: Optional[UUID] = None,
        referencia_tipo: Optional[str] = None,
        accion_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Método de compatibilidad con código existente. Redirige a crear_notificacion.
        """
        if self.db:
            notif = await self.crear_notificacion(
                usuario_id, titulo, mensaje, tipo, referencia_id, referencia_tipo, accion_url
            )
            return {
                "success": True,
                "enviado_a": usuario_id,
                "id": str(notif.id),
                "timestamp": notif.fecha_creacion.isoformat()
            }
        else:
            return {"success": False, "error": "No db session provided"}

    async def crear_notificacion(
        self,
        usuario_id: UUID,
        titulo: str,
        mensaje: str,
        tipo: str = "INFO",
        referencia_id: Optional[UUID] = None,
        referencia_tipo: Optional[str] = None,
        accion_url: Optional[str] = None
    ) -> Notificacion:
        """
        Crea una notificación, la guarda en BD, envía email y notifica por WebSocket,
        respetando las preferencias del usuario.
        """
        # 1. Obtener usuario y sus preferencias
        usuario = await self._obtener_usuario(usuario_id)
        if not usuario:
            raise ValueError("Usuario no encontrado")
        
        preferencias = usuario.preferencias_notificacion or {"email": True, "push": True}
        
        # 2. Guardar en base de datos
        notificacion = Notificacion(
            usuario_id=usuario_id,
            titulo=titulo,
            mensaje=mensaje,
            tipo=tipo,
            referencia_id=referencia_id,
            referencia_tipo=referencia_tipo,
            accion_url=accion_url
        )
        if self.db:
            self.db.add(notificacion)
            await self.db.commit()
            await self.db.refresh(notificacion)
        
        # 3. Notificar por WebSocket (en tiempo real) si está habilitado
        if preferencias.get("push", True):
            await self._enviar_websocket(notificacion)
        
        # 4. Enviar email (asíncrono sin bloquear) si está habilitado
        if preferencias.get("email", True):
            eventos = preferencias.get("eventos", {})
            evento_key = self._determinar_evento_key(titulo, referencia_tipo or "")
            
            if eventos.get(evento_key, True):
                asyncio.create_task(self._enviar_email(notificacion))
        
        return notificacion

    def _determinar_evento_key(self, titulo: str, referencia_tipo: str) -> str:
        """
        Determina la clave del evento basado en el título y tipo de referencia.
        """
        mapping = {
            "expediente": {
                "creado": "expediente_creado",
                "cancelado": "expediente_cancelado",
                "asignado": "asignacion_profesional"
            },
            "tarea": {
                "asignada": "tarea_asignada",
                "completada": "tarea_completada"
            },
            "workflow": {
                "avanzado": "workflow_avanzado",
                "completado": "workflow_completado"
            },
            "documento": {
                "subido": "documento_subido",
                "actualizado": "documento_validado"
            }
        }
        
        for key, events in mapping.items():
            if key in referencia_tipo.lower():
                for event_key, event_name in events.items():
                    if event_key in titulo.lower():
                        return event_name
        
        return "general"
    
    async def _enviar_websocket(self, notificacion: Notificacion):
        """Envía notificación por WebSocket."""
        data = {
            "id": str(notificacion.id) if getattr(notificacion, "id", None) else "",
            "titulo": notificacion.titulo,
            "mensaje": notificacion.mensaje,
            "tipo": notificacion.tipo,
            "fecha": notificacion.fecha_creacion.isoformat() if getattr(notificacion, "fecha_creacion", None) else datetime.utcnow().isoformat(),
            "leido": notificacion.leido,
            "accion_url": notificacion.accion_url
        }
        await manager.send_to_user(notificacion.usuario_id, data)
    
    async def _enviar_email(self, notificacion: Notificacion):
        """Envía notificación por email."""
        try:
            # Configuración SMTP (por defecto Mailtrap u otros)
            smtp_host = os.getenv("SMTP_HOST", "sandbox.smtp.mailtrap.io")
            smtp_port = int(os.getenv("SMTP_PORT", 2525))
            smtp_user = os.getenv("SMTP_USER", "")
            smtp_password = os.getenv("SMTP_PASSWORD", "")
            email_from = os.getenv("EMAIL_FROM", "notificaciones@kairos.com")
            
            if not smtp_user or not smtp_password:
                print("⚠️ SMTP no configurado, omitiendo envío de email")
                return
            
            # Obtener email del usuario
            usuario = await self._obtener_usuario(notificacion.usuario_id)
            if not usuario or not usuario.email:
                return
            
            # Crear mensaje
            msg = MIMEMultipart()
            msg['From'] = email_from
            msg['To'] = usuario.email
            msg['Subject'] = f"[KAIROS] {notificacion.titulo}"
            
            body = f"""
            <html>
            <body>
                <h2>{notificacion.titulo}</h2>
                <p>{notificacion.mensaje}</p>
                <hr>
                <p><small>KAIROS - Plataforma de Gestión Notarial</small></p>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(body, 'html'))
            
            # Enviar usando run_in_executor para no bloquear el event loop
            def send():
                with smtplib.SMTP(smtp_host, smtp_port) as server:
                    server.login(smtp_user, smtp_password)
                    server.send_message(msg)
            
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, send)
            
            print(f"📧 Email enviado a {usuario.email}")
            
        except Exception as e:
            print(f"⚠️ Error al enviar email: {e}")
    
    async def listar(
        self,
        usuario_id: UUID,
        limit: int = 20,
        offset: int = 0,
        solo_no_leidas: bool = False
    ) -> Dict[str, Any]:
        """Lista notificaciones de un usuario."""
        if not self.db:
            return {"items": [], "total": 0, "limit": limit, "offset": offset}

        query = select(Notificacion).where(
            Notificacion.usuario_id == usuario_id
        ).order_by(desc(Notificacion.fecha_creacion))
        
        if solo_no_leidas:
            query = query.where(Notificacion.leido == False)
        
        # Contar total
        total_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(total_query)
        total = total_result.scalar()
        
        query = query.offset(offset).limit(limit)
        result = await self.db.execute(query)
        notificaciones = result.scalars().all()
        
        return {
            "items": notificaciones,
            "total": total,
            "limit": limit,
            "offset": offset
        }
    
    async def marcar_leida(self, notificacion_id: UUID, usuario_id: UUID) -> bool:
        """Marca una notificación como leída."""
        if not self.db:
            return False
        result = await self.db.execute(
            update(Notificacion)
            .where(
                and_(
                    Notificacion.id == notificacion_id,
                    Notificacion.usuario_id == usuario_id
                )
            )
            .values(leido=True, leido_en=datetime.utcnow())
            .returning(Notificacion.id)
        )
        await self.db.commit()
        return result.scalar_one_or_none() is not None
    
    async def marcar_todas_leidas(self, usuario_id: UUID) -> int:
        """Marca todas las notificaciones de un usuario como leídas."""
        if not self.db:
            return 0
        result = await self.db.execute(
            update(Notificacion)
            .where(
                and_(
                    Notificacion.usuario_id == usuario_id,
                    Notificacion.leido == False
                )
            )
            .values(leido=True, leido_en=datetime.utcnow())
        )
        await self.db.commit()
        return result.rowcount
    
    async def contar_no_leidas(self, usuario_id: UUID) -> int:
        """Cuenta las notificaciones no leídas de un usuario."""
        if not self.db:
            return 0
        result = await self.db.execute(
            select(func.count())
            .where(
                and_(
                    Notificacion.usuario_id == usuario_id,
                    Notificacion.leido == False
                )
            )
        )
        return result.scalar()
