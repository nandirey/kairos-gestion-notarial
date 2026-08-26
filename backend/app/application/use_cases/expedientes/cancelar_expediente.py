from typing import Optional
import uuid
from uuid import UUID
from datetime import datetime
import logging

from app.application.use_cases.base import BaseUseCase
from app.core.workflow_engine import WorkflowEngine
from app.models.core import Expediente
from app.models.audit import Auditoria
from app.models.core import Usuario # imported to avoid errors but unused directly
from sqlalchemy import select

from app.services.notificacion_service import NotificacionService

logger = logging.getLogger(__name__)

class CancelarExpedienteUseCase(BaseUseCase):
    """
    Caso de uso para cancelar un expediente de forma lógica.
    - Cambia estado a CANCELADO
    - Aborta el workflow asociado
    - Libera recursos (responsable, etc.)
    - Registra auditoría
    """
    
    async def execute(
        self,
        expediente_id: UUID,
        usuario_id: UUID,
        motivo: str
    ) -> Expediente:
        # 1. Obtener expediente
        expediente = await self._get_expediente(expediente_id)
        if not expediente:
            raise ValueError("Expediente no encontrado")
        
        # 2. Verificar que no esté ya cancelado
        if getattr(expediente, "estado", None) == "CANCELADO":
            raise ValueError("El expediente ya está cancelado")
        
        # 3. Cambiar estado
        expediente.estado = "CANCELADO"
        expediente.activo = False
        expediente.fecha_cierre = datetime.utcnow()
        expediente.motivo_cancelacion = motivo
        expediente.id_usuario_cancelador = usuario_id
        
        # 4. Abortar workflow si existe
        if expediente.id_workflow_instance:
            await self._abortar_workflow(expediente.id_workflow_instance)
        
        # 5. Liberar recursos (desasignar responsable)
        responsable_anterior_id = expediente.id_responsable
        expediente.id_responsable = None
        
        # 6. Registrar auditoría
        await self._registrar_cancelacion(expediente, usuario_id, motivo)
        
        # 🔥 Notificación: Expediente cancelado
        notificacion_service = NotificacionService(self.db)
        
        # Notificar al creador
        if hasattr(expediente, 'id_creador') and expediente.id_creador:
            await notificacion_service.crear_notificacion(
                usuario_id=expediente.id_creador,
                titulo="🚫 Expediente Cancelado",
                mensaje=f"El expediente {getattr(expediente, 'codigo_exp', 'Desconocido')} ha sido cancelado. Motivo: {motivo}",
                tipo="WARNING",
                referencia_id=expediente.id_expediente,
                referencia_tipo="expediente",
                accion_url=f"/expedientes/{expediente.id_expediente}"
            )
        
        # Notificar al responsable (si es diferente)
        id_creador = getattr(expediente, 'id_creador', None)
        if responsable_anterior_id and responsable_anterior_id != id_creador:
            await notificacion_service.crear_notificacion(
                usuario_id=responsable_anterior_id,
                titulo="🚫 Expediente Cancelado",
                mensaje=f"El expediente {getattr(expediente, 'codigo_exp', 'Desconocido')} ha sido cancelado. Motivo: {motivo}",
                tipo="WARNING",
                referencia_id=expediente.id_expediente,
                referencia_tipo="expediente",
                accion_url=f"/expedientes/{expediente.id_expediente}"
            )
        
        # Notificar al usuario que realizó la cancelación (confirmación)
        if usuario_id not in [id_creador, responsable_anterior_id]:
            await notificacion_service.crear_notificacion(
                usuario_id=usuario_id,
                titulo="✅ Cancelación Realizada",
                mensaje=f"El expediente {getattr(expediente, 'codigo_exp', 'Desconocido')} fue cancelado exitosamente.",
                tipo="SUCCESS",
                referencia_id=expediente.id_expediente,
                referencia_tipo="expediente"
            )

        await self.db.commit()
        await self.db.refresh(expediente)
        
        logger.info(f"Expediente {expediente.id_expediente} cancelado por usuario {usuario_id}")
        
        return expediente
    
    async def _get_expediente(self, expediente_id: UUID) -> Optional[Expediente]:
        result = await self.db.execute(
            select(Expediente).where(Expediente.id_expediente == expediente_id)
        )
        return result.scalar_one_or_none()
    
    async def _abortar_workflow(self, instance_id: UUID):
        """Aborta una instancia de workflow en ejecución"""
        engine = WorkflowEngine(self.db)
        await engine.abort(instance_id)
    
    async def _registrar_cancelacion(self, expediente: Expediente, usuario_id: UUID, motivo: str):
        """Registra la cancelación en auditoría"""
        auditoria = Auditoria(
            id_auditoria=uuid.uuid4(),
            id_expediente=expediente.id_expediente,
            id_usuario=usuario_id,
            accion="CANCELAR_EXPEDIENTE",
            descripcion=f"Expediente cancelado. Motivo: {motivo}",
            fecha=datetime.utcnow(),
            metadatos={
                "estado_anterior": expediente.estado_actual,
                "paso_actual": expediente.paso_actual_orden,
                "responsable": str(expediente.id_responsable) if expediente.id_responsable else None
            }
        )
        self.db.add(auditoria)
