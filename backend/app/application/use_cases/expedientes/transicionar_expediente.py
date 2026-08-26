from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.core import Expediente, Usuario
from app.models.operation import Evento
from app.models.governance import Auditoria
from app.api.v1.schemas.expediente import TransicionExpedienteCreate, ExpedienteResponse
import json

from sqlalchemy.orm import selectinload
from datetime import datetime

from app.services.protocolo_service import ProtocoloService

async def transicionar_expediente_use_case(
    id_expediente: UUID,
    data: TransicionExpedienteCreate,
    session: AsyncSession,
    current_user: Usuario
) -> ExpedienteResponse:
    # 1. Obtener expediente
    stmt = select(Expediente).filter_by(id_expediente=id_expediente).options(
        selectinload(Expediente.partes),
        selectinload(Expediente.protocolo)
    )
    result = await session.execute(stmt)
    expediente = result.scalars().first()
    
    if not expediente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expediente no encontrado")
        
    estado_anterior = expediente.estado_actual
    orden_anterior = expediente.paso_actual_orden
    
    # 2. Validar transición y obtener nuevo estado
    protocolo = expediente.protocolo
    
    nuevo_orden = data.orden_nuevo_paso
    nuevo_estado = data.nombre_nuevo_estado
    
    if not nuevo_orden and not nuevo_estado:
        # Por defecto avanzar al siguiente si no se especifica
        nuevo_orden = orden_anterior + 1 if orden_anterior else 2
        
    if protocolo:
        if nuevo_orden:
            paso_destino = protocolo.get_paso_por_orden(nuevo_orden)
            if not paso_destino:
                raise HTTPException(status_code=400, detail=f"El paso {nuevo_orden} no existe en el protocolo")
            nuevo_estado = paso_destino["nombre"]
        elif nuevo_estado:
            # Buscar el orden correspondiente a ese nombre
            paso_destino = next((p for p in protocolo.pasos if p.get("nombre") == nuevo_estado), None)
            if not paso_destino:
                raise HTTPException(status_code=400, detail=f"El estado {nuevo_estado} no existe en el protocolo")
            nuevo_orden = paso_destino.get("orden")
            
    # Si no hay protocolo asignado (caso legacy), usar lo que mande pero sin validar pasos
    if not nuevo_estado:
        nuevo_estado = f"Paso {nuevo_orden}"
        
    # 3. Actualizar el estado del expediente
    expediente.paso_actual_orden = nuevo_orden
    expediente.estado_actual = nuevo_estado
    
    # Agregar al historial
    historial = expediente.historial_pasos or []
    # Copiar la lista (inmutablemente en SQLAlchemy)
    nuevo_historial = list(historial)
    nuevo_historial.append({
        "orden": nuevo_orden,
        "estado": nuevo_estado,
        "accion": data.accion,
        "fecha": str(datetime.utcnow()),
        "usuario": str(current_user.id_usuario)
    })
    expediente.historial_pasos = nuevo_historial
    
    # 4. Registrar Evento de Transición (Inmutable Event Log)
    evento = Evento(
        id_expediente=expediente.id_expediente,
        id_actor=current_user.id_usuario,
        tipo_evento="TRANSICION_ESTADO",
        payload={
            "accion": data.accion,
            "motivo": data.motivo,
            "observacion": data.observacion,
            "estado_anterior": estado_anterior,
            "estado_nuevo": nuevo_estado,
            "orden_anterior": orden_anterior,
            "orden_nuevo": nuevo_orden,
            "usuario": data.usuario
        }
    )
    session.add(evento)
    
    # 5. Auditoría
    auditoria = Auditoria(
        accion=f"TRANSICION_ESTADO_{data.accion}",
        id_usuario=current_user.id_usuario,
        contexto={
            "entidad_afectada": "Expediente",
            "id_entidad_afectada": str(expediente.id_expediente),
            "estado_anterior": estado_anterior,
            "estado_nuevo": nuevo_estado
        }
    )
    session.add(auditoria)
    
    await session.commit()
    await session.refresh(expediente)
    
    return expediente
