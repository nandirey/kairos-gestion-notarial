from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, Dict, Any
from uuid import UUID
import logging

from app.core.workflow_engine import WorkflowEngine
from app.core.workflow_context import WorkflowActor
from app.models.core import Expediente, Usuario
from app.models.workflow_instance import WorkflowInstance
from app.models.workflow_definition import WorkflowDefinition, CompiledWorkflow
from app.services.notificacion_service import NotificacionService

logger = logging.getLogger(__name__)

class ExpedienteWorkflowService:
    """Servicio intermediario entre Expedientes y Workflow Engine"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.engine = WorkflowEngine(db)
    
    async def iniciar_workflow_para_expediente(
        self,
        expediente_id: UUID,
        tipo_tramite: str,
        usuario_id: UUID,
        variables_iniciales: Optional[Dict[str, Any]] = None
    ) -> WorkflowInstance:
        """
        Inicia un workflow para un expediente recién creado
        """
        # 1. Buscar la definición de workflow para este tipo de trámite
        result_def = await self.db.execute(
            select(WorkflowDefinition).where(
                WorkflowDefinition.nombre == tipo_tramite,
                WorkflowDefinition.activo == True,
                WorkflowDefinition.es_ultima_version == True
            )
        )
        definition = result_def.scalar_one_or_none()
        
        if not definition:
            raise ValueError(f"No se encontró definición de workflow activa para '{tipo_tramite}'")
        
        # 2. Obtener el compiled workflow
        result_comp = await self.db.execute(
            select(CompiledWorkflow).where(
                CompiledWorkflow.definition_id == definition.id,
                CompiledWorkflow.is_valid == True
            ).order_by(CompiledWorkflow.compiled_at.desc())
        )
        compiled = result_comp.scalars().first()
        
        if not compiled:
            raise ValueError(f"No hay compiled workflow para '{tipo_tramite}'")
        
        # 3. Iniciar la instancia del workflow
        instance = await self.engine.start(
            compiled_workflow_id=compiled.id,
            expediente_id=expediente_id,
            initial_variables=variables_iniciales or {}
        )
        
        # 4. Sincronizar estado en el expediente
        await self._sincronizar_expediente(expediente_id, instance)
        
        return instance
    
    async def completar_paso_actual(
        self,
        expediente_id: UUID,
        usuario_id: UUID,
        variables: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Completa el paso actual del workflow asociado al expediente
        """
        # 1. Obtener el expediente y su instancia de workflow
        expediente = await self._obtener_expediente(expediente_id)
        if not expediente:
            raise ValueError("Expediente no encontrado")
        
        if not expediente.id_workflow_instance:
            raise ValueError("El expediente no tiene una instancia de workflow asociada")
        
        # 2. Obtener el usuario como actor
        actor = await self._obtener_actor(usuario_id)
        
        # 3. Completar el paso en el engine
        result = await self.engine.complete_step(
            instance_id=expediente.id_workflow_instance,
            variables=variables or {},
            actor=actor
        )
        
        # 4. Sincronizar estado en el expediente
        instance = await self._obtener_instancia(expediente.id_workflow_instance)
        await self._sincronizar_expediente(expediente_id, instance)
        
        # 🔥 Notificación: Avance de workflow
        if result.get("status") in ["RUNNING", "COMPLETED"]:
            notificacion_service = NotificacionService(self.db)
            nuevo_paso = result.get("current_step", {}).get("nombre", "desconocido")
            codigo_exp = getattr(expediente, 'codigo_exp', 'Desconocido')
            
            # Notificar al responsable
            if expediente.id_responsable and expediente.id_responsable != usuario_id:
                await notificacion_service.crear_notificacion(
                    usuario_id=expediente.id_responsable,
                    titulo="🔄 Expediente Avanzó",
                    mensaje=f"El expediente {codigo_exp} avanzó al paso: {nuevo_paso}.",
                    tipo="INFO",
                    referencia_id=expediente.id_expediente,
                    referencia_tipo="expediente",
                    accion_url=f"/expedientes/{expediente.id_expediente}"
                )
            
            # Notificar al creador (si es diferente)
            if expediente.id_creador and expediente.id_creador not in [expediente.id_responsable, usuario_id]:
                await notificacion_service.crear_notificacion(
                    usuario_id=expediente.id_creador,
                    titulo="🔄 Expediente Avanzó",
                    mensaje=f"El expediente {codigo_exp} avanzó al paso: {nuevo_paso}.",
                    tipo="INFO",
                    referencia_id=expediente.id_expediente,
                    referencia_tipo="expediente",
                    accion_url=f"/expedientes/{expediente.id_expediente}"
                )
            
            # Si el workflow se completó
            if result.get("status") == "COMPLETED":
                # Notificar a todos los involucrados
                for notif_usuario_id in [expediente.id_creador, expediente.id_responsable]:
                    if notif_usuario_id:
                        await notificacion_service.crear_notificacion(
                            usuario_id=notif_usuario_id,
                            titulo="🎉 Expediente Completado",
                            mensaje=f"El expediente {codigo_exp} ha sido completado exitosamente.",
                            tipo="SUCCESS",
                            referencia_id=expediente.id_expediente,
                            referencia_tipo="expediente",
                            accion_url=f"/expedientes/{expediente.id_expediente}"
                        )
        
        return result
    
    async def obtener_estado_expediente(self, expediente_id: UUID) -> Dict[str, Any]:
        """
        Obtiene el estado del workflow para un expediente
        """
        expediente = await self._obtener_expediente(expediente_id)
        if not expediente:
            raise ValueError("Expediente no encontrado")
        
        if not expediente.id_workflow_instance:
            # Para expedientes legacy, generamos un timeline básico para el visualizador
            estado_actual = expediente.estado_actual or "INICIO"
            paso = expediente.paso_actual_orden or 1
            
            es_fin = estado_actual in ["FINALIZADO", "CANCELADO"]
            
            timeline = [
                {
                    "id": "paso_1",
                    "nombre": "Inicio del Trámite",
                    "tipo": "human",
                    "es_actual": paso == 1 and not es_fin,
                    "es_completado": paso > 1 or es_fin
                },
                {
                    "id": "paso_2",
                    "nombre": "En Proceso",
                    "tipo": "human",
                    "es_actual": paso > 1 and not es_fin,
                    "es_completado": es_fin
                },
                {
                    "id": "paso_3",
                    "nombre": "Finalizado" if estado_actual != "CANCELADO" else "Cancelado",
                    "tipo": "auto",
                    "es_actual": es_fin,
                    "es_completado": es_fin
                }
            ]
            
            return {
                "status": "LEGACY",
                "message": "Este expediente usa el flujo de trabajo clásico",
                "timeline": timeline,
                "current_step": "Finalizado" if es_fin else "En Proceso" if paso > 1 else "Inicio"
            }
        
        return await self.engine.get_status(expediente.id_workflow_instance)
    
    # ============================================
    # Métodos Internos
    # ============================================
    
    async def _sincronizar_expediente(
        self,
        expediente_id: UUID,
        instance: WorkflowInstance
    ) -> None:
        """
        Sincroniza el estado del expediente con el de la instancia de workflow
        """
        expediente = await self._obtener_expediente(expediente_id)
        if not expediente:
            return
        
        # Actualizar estado del expediente
        expediente.id_workflow_instance = instance.id_workflow_instance
        expediente.estado_actual = instance.current_step_id or "INICIO"
        expediente.paso_actual_orden = instance.paso_actual_orden or 1
        
        # Si el workflow está completado, actualizar estado del expediente
        if instance.status == "COMPLETED":
            expediente.estado_actual = "COMPLETADO"
        
        await self.db.commit()
    
    async def _obtener_expediente(self, expediente_id: UUID) -> Optional[Expediente]:
        result = await self.db.execute(
            select(Expediente).where(Expediente.id_expediente == expediente_id)
        )
        return result.scalar_one_or_none()
    
    async def _obtener_instancia(self, instance_id: UUID) -> Optional[WorkflowInstance]:
        result = await self.db.execute(
            select(WorkflowInstance).where(WorkflowInstance.id_workflow_instance == instance_id)
        )
        return result.scalar_one_or_none()
    
    async def _obtener_actor(self, usuario_id: UUID) -> WorkflowActor:
        result = await self.db.execute(
            select(Usuario).where(Usuario.id_usuario == usuario_id)
        )
        usuario = result.scalar_one_or_none()
        
        if not usuario:
            raise ValueError("Usuario no encontrado")
            
        return WorkflowActor(
            user_id=usuario.id_usuario,
            role=usuario.rol,
            name=f"{usuario.nombre} {usuario.apellido}"
        )
