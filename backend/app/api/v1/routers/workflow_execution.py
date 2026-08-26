from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any
from uuid import UUID

from app.infrastructure.database.session import get_async_session
from app.services.workflow_engine import WorkflowEngine
from app.api.deps import get_current_active_user
from app.models.core import Usuario

router = APIRouter(tags=["Workflows (Ejecución)"])

@router.get("/workflows/expedientes/{id_expediente}/visual")
async def obtener_visual(
    id_expediente: UUID = Path(...),
    session: AsyncSession = Depends(get_async_session)
) -> Dict[str, Any]:
    """Obtiene el workflow completo para visualización."""
    engine = WorkflowEngine(session)
    return await engine.obtener_workflow_visual(id_expediente)

@router.post("/workflows/expedientes/{id_expediente}/ejecutar")
async def ejecutar_reglas(
    id_expediente: UUID = Path(...),
    current_user: Usuario = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
) -> Dict[str, Any]:
    """Intenta avanzar el expediente al siguiente estado evaluando todas las reglas de avance de las transiciones disponibles."""
    engine = WorkflowEngine(session)
    # Primero intentar avance manual/directo para el MVP (que salte al siguiente estado válido)
    try:
        resultado = await engine.avanzar_estado_manual(id_expediente, current_user.id_usuario)
        return {"ejecutadas": [resultado], "pendientes": [], "estado_actual": resultado["estado_nuevo"]}
    except Exception as e:
        # Si falla intentar evaluar condiciones automáticas
        return await engine.evaluar_y_ejecutar(id_expediente, current_user.id_usuario)

@router.get("/workflows/expedientes/{id_expediente}/siguientes-acciones")
async def get_siguientes_acciones(
    id_expediente: UUID = Path(...),
    session: AsyncSession = Depends(get_async_session)
) -> List[Dict[str, Any]]:
    """Lista las transiciones salientes desde el estado actual del expediente y muestra si cumplen los requisitos para ser ejecutadas."""
    engine = WorkflowEngine(session)
    expediente = await engine._obtener_expediente(id_expediente)
    if not expediente.id_estado_actual:
        return []
    transiciones = await engine._obtener_transiciones_disponibles(expediente.id_workflow, expediente.id_estado_actual)
    return [{"id": t.id_transicion, "nombre": t.nombre, "tipo": t.tipo} for t in transiciones]
