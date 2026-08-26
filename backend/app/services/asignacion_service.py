from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from uuid import UUID
import json

from app.models.core import Expediente, Usuario
from fastapi import HTTPException
from app.services.notificacion_service import NotificacionService

class ValidationError(Exception):
    pass

class PermissionError(Exception):
    pass

class AsignacionService:
    """
    Servicio de gestión de asignación de profesionales a expedientes
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ============================================
    # Métodos Principales
    # ============================================
    
    async def asignar_responsable(
        self,
        expediente_id: UUID,
        responsable_id: UUID,
        usuario_asignador_id: UUID,
        notas: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Asigna un profesional a un expediente.
        
        Si el asignador es el mismo que el responsable, es una auto-asignación.
        """
        expediente = await self._obtener_expediente(expediente_id)
        responsable = await self._obtener_usuario(responsable_id)
        asignador = await self._obtener_usuario(usuario_asignador_id)
        
        # Validaciones
        await self._validar_asignacion(expediente, responsable, asignador)
        
        # Verificar carga de trabajo del profesional
        carga = await self._verificar_carga_trabajo(responsable_id)
        if carga["expedientes_activos"] >= 15:
            raise ValidationError(
                f"El profesional {responsable.nombre} tiene "
                f"demasiados expedientes activos ({carga['expedientes_activos']})."
            )
        
        # Registrar historial antes de cambiar
        if expediente.id_responsable:
            await self._registrar_historial(
                expediente,
                "reasignacion",
                {
                    "desde": str(expediente.id_responsable),
                    "hacia": str(responsable_id),
                    "razon": notas or "Reasignación manual"
                }
            )
        else:
            await self._registrar_historial(
                expediente,
                "asignacion",
                {
                    "responsable": str(responsable_id),
                    "asignador": str(usuario_asignador_id),
                    "razon": notas or "Asignación inicial"
                }
            )
        
        # Actualizar expediente
        expediente.id_responsable = responsable_id
        expediente.fecha_asignacion = datetime.utcnow()
        expediente.id_usuario_asignador = usuario_asignador_id
        expediente.estado_asignacion = "asignado"
        
        await self.db.commit()
        await self.db.refresh(expediente)
        
        # 🔥 Disparar notificación al profesional asignado
        await self._notificar_asignacion(expediente, responsable, asignador)
        
        return {
            "success": True,
            "expediente_id": str(expediente_id),
            "responsable": {
                "id": str(responsable.id_usuario),
                "nombre": responsable.nombre,
                "email": responsable.email
            },
            "asignador": {
                "id": str(asignador.id_usuario),
                "nombre": asignador.nombre
            },
            "fecha_asignacion": expediente.fecha_asignacion.isoformat(),
            "mensaje": f"Expediente asignado a {responsable.nombre}"
        }
    
    async def auto_asignar(
        self,
        expediente_id: UUID,
        profesional_id: UUID
    ) -> Dict[str, Any]:
        """
        Auto-asignación de un profesional a un expediente.
        """
        return await self.asignar_responsable(
            expediente_id,
            profesional_id,
            profesional_id,
            notas="Auto-asignación desde bandeja de entrada"
        )
    
    async def obtener_pendientes(
        self,
        limit: int = 20,
        offset: int = 0,
        prioridad: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Obtiene expedientes sin asignar (bandeja de entrada)
        """
        query = select(Expediente).where(
            and_(
                Expediente.estado_asignacion == "pendiente",
                Expediente.id_responsable.is_(None)
            )
        )
        
        if prioridad:
            query = query.where(Expediente.prioridad_asignacion == prioridad)
        
        # Ordenar por prioridad y fecha
        query = query.order_by(
            Expediente.prioridad_asignacion.desc(),
            Expediente.fecha_apertura.asc()
        )
        
        query = query.offset(offset).limit(limit)
        
        result = await self.db.execute(query)
        expedientes = result.scalars().all()
        
        total = await self._contar_pendientes(prioridad)
        
        return {
            "items": expedientes,
            "total": total,
            "limit": limit,
            "offset": offset
        }
    
    async def obtener_carga_profesionales(self) -> List[Dict[str, Any]]:
        """
        Obtiene la carga de trabajo actual de cada profesional
        """
        # Obtener todos los profesionales activos
        query = select(Usuario).where(
            and_(
                Usuario.rol.in_(["NOTARIO", "ADMINISTRADOR"]),
                Usuario.activo == True
            )
        )
        result = await self.db.execute(query)
        profesionales = result.scalars().all()
        
        carga = []
        for profesional in profesionales:
            # Contar expedientes activos
            query_exp = select(func.count()).select_from(Expediente).where(
                and_(
                    Expediente.id_responsable == profesional.id_usuario,
                    Expediente.estado_asignacion.in_(["asignado", "en_revision"])
                )
            )
            result_exp = await self.db.execute(query_exp)
            activos = result_exp.scalar()
            
            # Contar expedientes completados (último mes)
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            query_comp = select(func.count()).select_from(Expediente).where(
                and_(
                    Expediente.id_responsable == profesional.id_usuario,
                    Expediente.estado_asignacion == "completado",
                    Expediente.fecha_asignacion >= thirty_days_ago
                )
            )
            result_comp = await self.db.execute(query_comp)
            completados = result_comp.scalar()
            
            carga.append({
                "profesional_id": str(profesional.id_usuario),
                "nombre": profesional.nombre,
                "email": profesional.email,
                "expedientes_activos": activos,
                "expedientes_completados_30d": completados,
                "capacidad_recomendada": 15,
                "porcentaje_carga": round((activos / 15) * 100, 1) if activos else 0.0
            })
        
        # Ordenar por carga
        carga.sort(key=lambda x: x["expedientes_activos"])
        
        return carga
    
    # ============================================
    # Métodos de Validación
    # ============================================
    
    async def _validar_asignacion(
        self,
        expediente: Expediente,
        responsable: Usuario,
        asignador: Usuario
    ) -> None:
        """
        Valida que la asignación sea posible
        """
        # Validar que el profesional sea válido
        if responsable.rol not in ["NOTARIO", "ADMINISTRADOR"]:
            raise ValidationError("El usuario seleccionado no es un profesional válido")
        
        # Validar que el expediente no esté cerrado
        if expediente.estado_asignacion == "completado":
            raise ValidationError("No se puede asignar un expediente completado")
        
        # Validar que no esté ya asignado al mismo usuario
        if expediente.id_responsable == responsable.id_usuario:
            raise ValidationError("El expediente ya está asignado a este profesional")
    
    async def _verificar_carga_trabajo(self, usuario_id: UUID) -> Dict[str, Any]:
        """
        Verifica la carga de trabajo de un profesional
        """
        # Contar expedientes activos
        query = select(func.count()).select_from(Expediente).where(
            and_(
                Expediente.id_responsable == usuario_id,
                Expediente.estado_asignacion.in_(["asignado", "en_revision"])
            )
        )
        result = await self.db.execute(query)
        activos = result.scalar()
        
        return {
            "expedientes_activos": activos,
            "capacidad_maxima": 15,
            "disponible": 15 - activos
        }
    
    # ============================================
    # Métodos de Auditoría
    # ============================================
    
    async def _registrar_historial(
        self,
        expediente: Expediente,
        accion: str,
        datos: Dict[str, Any]
    ) -> None:
        """
        Registra una acción en el historial de asignaciones
        """
        historial = expediente.historial_asignaciones or []
        
        entrada = {
            "fecha": datetime.utcnow().isoformat(),
            "accion": accion,
            "datos": datos
        }
        
        # Como es JSONB o CustomJSON y puede mutar, necesitamos asignar de nuevo
        historial.append(entrada)
        expediente.historial_asignaciones = list(historial)
    
    # ============================================
    # Métodos de Notificación
    # ============================================
    
    async def _notificar_asignacion(
        self,
        expediente: Expediente,
        responsable: Usuario,
        asignador: Usuario
    ) -> None:
        """
        Envía una notificación al profesional asignado
        """
        if responsable.id_usuario != asignador.id_usuario:
            notificacion_service = NotificacionService(self.db)
            
            # Notificar al profesional asignado
            await notificacion_service.crear_notificacion(
                usuario_id=responsable.id_usuario,
                titulo="👤 Asignado como Responsable",
                mensaje=f"Has sido asignado como responsable del expediente {getattr(expediente, 'codigo_exp', 'Desconocido')}.",
                tipo="INFO",
                referencia_id=expediente.id_expediente,
                referencia_tipo="expediente",
                accion_url=f"/expedientes/{expediente.id_expediente}"
            )
            
            # Notificar al asignador (confirmación)
            if asignador.id_usuario != responsable.id_usuario:
                await notificacion_service.crear_notificacion(
                    usuario_id=asignador.id_usuario,
                    titulo="✅ Asignación Realizada",
                    mensaje=f"Se asignó a {responsable.nombre} como responsable del expediente {getattr(expediente, 'codigo_exp', 'Desconocido')}.",
                    tipo="SUCCESS",
                    referencia_id=expediente.id_expediente,
                    referencia_tipo="expediente"
                )
    
    # ============================================
    # Métodos de Consulta
    # ============================================
    
    async def _contar_pendientes(self, prioridad: Optional[str] = None) -> int:
        """
        Cuenta los expedientes pendientes
        """
        query = select(func.count()).select_from(Expediente).where(
            and_(
                Expediente.estado_asignacion == "pendiente",
                Expediente.id_responsable.is_(None)
            )
        )
        
        if prioridad:
            query = query.where(Expediente.prioridad_asignacion == prioridad)
        
        result = await self.db.execute(query)
        return result.scalar()
    
    async def _obtener_expediente(self, expediente_id: UUID) -> Expediente:
        """Obtiene un expediente por ID"""
        result = await self.db.execute(
            select(Expediente).where(Expediente.id_expediente == expediente_id)
        )
        expediente = result.scalar_one_or_none()
        if not expediente:
            raise ValueError(f"Expediente {expediente_id} no encontrado")
        return expediente
    
    async def _obtener_usuario(self, usuario_id: UUID) -> Usuario:
        """Obtiene un usuario por ID"""
        result = await self.db.execute(
            select(Usuario).where(Usuario.id_usuario == usuario_id)
        )
        usuario = result.scalar_one_or_none()
        if not usuario:
            raise ValueError(f"Usuario {usuario_id} no encontrado")
        return usuario
